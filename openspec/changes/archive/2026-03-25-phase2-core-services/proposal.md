## Why

Phase 1 骨架已完成（LangGraph 图编译、API 路由、状态定义），但所有 9 个节点返回 stub 数据。需要实现核心服务层，使系统能对真实 GitHub PR 获取 diff 并发布 review comment，完成从 stub 到可用的跨越。

## What Changes

- 新增 `app/services/github_service.py`：封装 PyGithub，获取 PR 详情、diff、文件列表，发布 Review（inline comments + summary）
- 新增 `app/services/git_service.py`：本地 git 操作（fetch、checkout、读取文件内容）
- 新增 `app/services/llm_service.py`：LLM 工厂，根据配置返回 ChatOpenAI 或 ChatAnthropic
- 新增 `app/tools/diff_parser.py`：解析 unified diff，映射文件行号到 GitHub diff position
- 实现 `fetch_pr_metadata` 节点：调用 github_service 获取真实 PR 数据填充状态
- 实现 `post_review` 节点：调用 github_service 将 review 结果原子提交到 GitHub

## Capabilities

### New Capabilities
- `github-integration`: PyGithub 封装，PR 数据获取与 Review 发布
- `git-local-ops`: 本地仓库 git 操作（fetch、checkout、文件读取）
- `llm-factory`: 多 LLM provider 工厂（OpenAI/Anthropic），统一接口
- `diff-parsing`: Unified diff 解析与 GitHub diff position 映射

### Modified Capabilities
- `review-workflow`: `fetch_pr_metadata` 和 `post_review` 节点从 stub 升级为真实实现

## Impact

- **代码**：新增 3 个 service 文件 + 1 个 tool 文件，修改 `app/agents/nodes.py` 中 2 个节点
- **依赖**：已在 pyproject.toml 中声明（PyGithub、langchain-openai、langchain-anthropic、GitPython）
- **外部系统**：需要 GitHub Token 和 LLM API Key 配置才能运行
- **API 行为**：`POST /review` 将返回真实 GitHub review 数据而非 stub
