## Context

Phase 1 骨架已完成：LangGraph 9 节点图已编译、FastAPI 路由已接入、`PRReviewState` 已定义。所有节点返回 stub 数据。本阶段目标是实现核心服务层，使 `fetch_pr_metadata` 和 `post_review` 两个节点能操作真实 GitHub PR，同时建立 LLM 和本地 git 服务的基础设施。

现有配置（`app/core/config.py`）已包含所有必要字段：`GITHUB_TOKEN`、`LLM_PROVIDER`、`LLM_MODEL`、API keys 等。依赖已在 `pyproject.toml` 中声明。

## Goals / Non-Goals

**Goals:**
- 实现 `github_service.py`：通过 PyGithub 获取 PR 元数据、diff、文件列表，并发布 Review
- 实现 `git_service.py`：本地仓库 fetch/checkout，读取特定 commit 的文件内容
- 实现 `llm_service.py`：统一的 LLM 工厂，支持 OpenAI 和 Anthropic
- 实现 `diff_parser.py`：解析 unified diff，正确映射行号到 GitHub diff position
- 将 `fetch_pr_metadata` 和 `post_review` 节点从 stub 升级为真实实现

**Non-Goals:**
- 不实现 review 逻辑节点（`smart_filter`、`review_files`、`synthesize`）—— Phase 3 范围
- 不实现 OpenViking 集成（`load_context`、`check_incremental`、`persist_results`）—— Phase 4 范围
- 不实现安全扫描（`run_security_scan`）—— Phase 3 范围
- 不添加新的配置字段（已有字段足够）

## Decisions

### 1. GitHub 服务使用 PyGithub 而非 REST 直调

**选择**：PyGithub 封装
**原因**：PyGithub 提供类型化 API、自动分页、rate limit 处理。项目已声明依赖。
**替代方案**：httpx 直调 GitHub REST API —— 更轻量但需自行处理认证、分页、错误码。

### 2. GitHub Review 采用一次性原子提交

**选择**：使用 `create_review()` 一次提交所有 inline comments + summary
**原因**：避免逐条 comment 造成的通知轰炸，GitHub Review API 原生支持原子提交。
**实现**：`post_review` 节点调用 `PullRequest.create_review(body=summary, event=review_event, comments=[...])`

### 3. Diff position 映射策略

**选择**：自行解析 unified diff 计算 position
**原因**：GitHub Review API 的 `position` 字段是 diff 中的行偏移（从 hunk header 起算），需要解析 diff 来映射源码行号。
**实现**：`diff_parser.py` 解析 `@@ -a,b +c,d @@` hunk headers，构建 `(file, line) → position` 映射表。

### 4. LLM 工厂使用 LangChain ChatModel 抽象

**选择**：返回 `BaseChatModel` 实例（`ChatOpenAI` 或 `ChatAnthropic`）
**原因**：LangGraph 节点可直接使用，后续 Phase 3 的 `review_files` 节点无需关心具体 provider。
**替代方案**：直接使用 provider SDK —— 失去 LangChain 工具链集成能力。

### 5. Git 操作使用 GitPython

**选择**：GitPython（`git` 包）
**原因**：已在依赖中，提供 Pythonic API 操作本地仓库。
**操作范围**：`fetch`、`checkout`、`show`（读取特定 commit 的文件内容），不涉及 push。

## Risks / Trade-offs

- **[GitHub API Rate Limit]** → PyGithub 内置 rate limit 检测；大 PR 的 diff 可能需要多次 API 调用。短期可接受，后续可加 token rotation。
- **[Diff position 计算错误]** → inline comment 将定位到错误行。通过单元测试验证多种 diff 格式（新增文件、删除文件、重命名、binary）来缓解。
- **[本地仓库不存在]** → `git_service` 需要预配置的本地 clone。`fetch_pr_metadata` 节点将在仓库不存在时设置 `state["error"]` 并短路。
- **[LLM API Key 未配置]** → `llm_service` 在创建时校验，抛出明确异常。Phase 2 中 LLM 服务仅被构建但不被调用（review 节点仍为 stub）。
