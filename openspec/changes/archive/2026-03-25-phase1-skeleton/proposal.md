## Why

项目需要一个可运行的端到端骨架，让 LangGraph 状态机、FastAPI API 层和所有模块能串联起来。当前项目只有空目录和最小化的 FastAPI 入口，无法验证任何功能。Phase 1 用 stub 实现打通整条链路，为后续 Phase 2-5 的真实逻辑填充提供可测试的基础。

## What Changes

- 新增 `app/schemas/state.py`：定义 `PRReviewState` TypedDict 及相关类型（`InlineComment`, `FileReviewResult`, `SecurityFinding`），作为 LangGraph 状态机的数据契约
- 新增 `app/schemas/api.py`：定义 API 层 Pydantic 模型（`ManualReviewRequest`, `ReviewResponse`, `WebhookPayload`）
- 扩展 `app/core/config.py`：新增 `ANTHROPIC_API_KEY`, `LLM_PROVIDER`, `LLM_MODEL`, `OPENVIKING_DATA_PATH`, `REPOS_BASE_PATH`, `MAX_FILES_TO_REVIEW` 配置字段
- 新增 `app/agents/graph.py`：构建 9 节点的 LangGraph StateGraph 并编译
- 新增 `app/agents/nodes.py`：9 个节点函数的 stub 实现（返回硬编码/空数据）
- 新增 `app/api/webhook.py`：`POST /webhook/github` 端点，验证签名并后台启动 review
- 新增 `app/api/review.py`：`POST /review` 手动触发端点 + `GET /review/{id}` 状态查询
- 修改 `app/main.py`：挂载 API 路由
- 新增所有包的 `__init__.py`
- 更新 `pyproject.toml`：添加 `langchain-anthropic`, `langchain-community`, `openviking` 依赖
- 更新 `.env.example`：补充新增配置项

## Capabilities

### New Capabilities
- `review-state`: PR Review 状态定义——LangGraph 状态机的核心数据契约，定义所有节点间传递的数据结构
- `review-workflow`: Review 工作流编排——9 节点 LangGraph 状态机的图定义和 stub 节点实现
- `review-api`: Review API 层——Webhook 接收和手动触发的 HTTP 端点

### Modified Capabilities

（无现有 capability 需要修改）

## Impact

- **代码**: `app/` 下新增约 10 个文件，修改 `main.py` 和 `config.py`
- **依赖**: `pyproject.toml` 新增 3 个依赖包
- **API**: 新增 3 个 HTTP 端点（`POST /webhook/github`, `POST /review`, `GET /review/{id}`）
- **配置**: `.env.example` 新增 5 个环境变量
