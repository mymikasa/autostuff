## Context

Phase 1 建立了 LangGraph 工作流骨架（9 节点状态机），Phase 2 实现了 GitHub PR 获取、本地 git 操作、LLM 工厂和 diff 解析。当前 `smart_filter`、`review_files`、`synthesize`、`run_security_scan` 四个节点返回空数据，agent 无法执行实际审查。

现有基础设施：
- `PRReviewState` 已定义所有字段（包括 review 结果字段）
- `GitHubService` 可获取 PR diff 和发布 review
- `LLMService` 提供 `ChatOpenAI` / `ChatAnthropic` 实例
- `diff_parser` 可解析 unified diff 并映射行号到 GitHub position

## Goals / Non-Goals

**Goals:**
- 实现文件智能筛选，避免 review 无关文件（lock files、生成代码等）
- 实现 LLM 多维度代码审查，生成精确定位到 diff 行号的 inline comments
- 实现审查结果合并、去重和总结，自动决定 review 结论
- 集成 Bandit + Semgrep 安全扫描，将发现注入 LLM 审查上下文

**Non-Goals:**
- OpenViking 集成（Phase 4）
- `load_context` 和 `check_incremental` 节点实现（Phase 4）
- 错误处理加固和重试逻辑（Phase 5）
- 自定义 review 规则解析（依赖 Phase 4 的 .review.md 加载）

## Decisions

### 1. Prompt 策略：单文件独立审查 + 全局汇总

每个文件独立构建 prompt 并调用 LLM，最后用一个汇总 prompt 合并所有结果。

**理由**：单文件 prompt 可控制 token 量，便于并发处理；汇总步骤可跨文件去重和产生全局视角。
**替代方案**：一次性把所有文件放进一个 prompt——对大 PR 会超 token 限制，且无法并发。

### 2. 并发策略：asyncio.gather + 信号量限制

`review_files` 使用 `asyncio.Semaphore(5)` 限制并发，通过 `asyncio.gather` 并行调用 LLM。

**理由**：避免同时发出过多 LLM API 请求导致 rate limit，5 是 OpenAI/Anthropic API 的安全并发数。
**替代方案**：串行处理——太慢；无限并发——易触发 rate limit。

### 3. LLM 输出格式：结构化 JSON

要求 LLM 以 JSON 格式输出 review comments，包含 path、line、category、severity、body 字段。使用 LangChain 的 `with_structured_output` 或在 prompt 中约束 JSON 格式并手动解析。

**理由**：结构化输出可直接映射到 `InlineComment` schema，减少后处理复杂度。
**替代方案**：自由文本输出再正则提取——不可靠，容易丢失信息。

### 4. 安全扫描：子进程调用 + JSON 输出解析

通过 `asyncio.create_subprocess_exec` 运行 Bandit（`--format json`）和 Semgrep（`--json`），解析 JSON 输出为 `SecurityFinding` 列表。

**理由**：两个工具都支持 JSON 输出，解析可靠；子进程隔离不影响主进程。
**替代方案**：Python API 直接调用 Bandit——Semgrep 无 Python API，不统一。

### 5. Review 结论决策：基于 severity 计数

- 有任何 `critical` severity → `REQUEST_CHANGES`
- 有 `warning` 但无 `critical` → `COMMENT`
- 仅 `suggestion` 或无 comment → `APPROVE`

**理由**：简单、可预测、可解释。
**替代方案**：让 LLM 决定——不确定性高，用户难以预测行为。

### 6. 文件筛选：纯规则评分，不调用 LLM

`file_classifier` 使用确定性规则（文件扩展名、路径模式、改动行数）评分，不涉及 LLM。

**理由**：筛选是预处理步骤，需要快速且确定性；LLM 调用留给审查阶段。

## Risks / Trade-offs

- **[LLM JSON 输出不稳定]** → 添加 JSON 解析容错：尝试 `with_structured_output`，fallback 到正则提取 JSON 块
- **[安全工具未安装]** → `security_service` 在工具不可用时返回空结果并 log warning，不阻断流程
- **[大文件 token 溢出]** → `review.py` prompt 对文件内容做截断（保留 diff 相关行 ± 上下文），设置最大 token 预算
- **[Semgrep 扫描慢]** → 与 Bandit 并发运行；设置超时（60s），超时则跳过
