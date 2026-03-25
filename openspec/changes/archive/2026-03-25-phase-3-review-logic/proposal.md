## Why

Phase 1 和 Phase 2 已完成端到端骨架和核心服务（GitHub PR 获取、本地 git 操作、LLM 工厂、diff 解析、review 发布）。但工作流中 `smart_filter`、`review_files`、`synthesize`、`run_security_scan` 四个节点仍是 stub，PR review agent 无法执行真正的代码审查。Phase 3 将实现审查核心逻辑，使 agent 能对 PR 进行多维度（质量/安全/风格/性能）的 LLM 代码审查并生成精准的 inline comments。

## What Changes

- 新增 `app/prompts/review.py`：构建单文件 review prompt（文件内容 + diff + 规则 + 安全发现）
- 新增 `app/prompts/summary.py`：构建汇总 prompt，生成整体评价和 review 结论
- 新增 `app/tools/file_classifier.py`：基于规则的文件风险评分与智能筛选
- 新增 `app/services/security_service.py`：运行 Bandit + Semgrep 子进程并解析结果
- 实现 `smart_filter` 节点：调用 file_classifier 对文件排序筛选
- 实现 `review_files` 节点：LLM 逐文件并发审查（批处理，每批 5 个）
- 实现 `synthesize` 节点：合并 comments、去重、生成 summary、决定 APPROVE/REQUEST_CHANGES/COMMENT
- 实现 `run_security_scan` 节点：调用 security_service 收集安全扫描结果

## Capabilities

### New Capabilities
- `file-classification`: 基于规则的文件风险评分引擎，按文件类型/改动量/安全敏感路径/自动生成等维度评分，决定哪些文件需要 review
- `review-prompts`: LLM review prompt 构建，包括单文件审查 prompt 和汇总 prompt，支持多维度审查（bug/安全/风格/性能）
- `security-scanning`: 集成 Bandit + Semgrep 外部安全扫描工具，解析 JSON 输出为结构化安全发现
- `review-orchestration`: 协调 smart_filter → review_files → synthesize 的审查流程，包括并发批处理和结果合并

### Modified Capabilities
- `review-workflow`: 将 `smart_filter`、`review_files`、`synthesize`、`run_security_scan` 四个 stub 节点替换为真实实现

## Impact

- **代码变更**：新增 4 个文件，修改 `app/agents/nodes.py` 中 4 个节点函数
- **依赖**：需要 `bandit` 和 `semgrep` 作为安全扫描工具（系统级或 pip 安装）
- **API**：无 API 变更，输入输出 schema 与 Phase 1 定义一致
- **LLM 调用**：`review_files` 和 `synthesize` 节点将产生实际 LLM API 调用，需要配置有效的 LLM API key
