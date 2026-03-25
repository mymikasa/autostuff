## 1. 包结构与依赖

- [x] 1.1 为所有子包创建 `__init__.py`（schemas, agents, api, services, tools, prompts）
- [x] 1.2 更新 `pyproject.toml` 添加新依赖（langchain-anthropic, langchain-community, openviking）
- [x] 1.3 更新 `.env.example` 补充新增环境变量（ANTHROPIC_API_KEY, LLM_PROVIDER, LLM_MODEL, OPENVIKING_DATA_PATH, REPOS_BASE_PATH, MAX_FILES_TO_REVIEW）

## 2. 配置扩展

- [x] 2.1 扩展 `app/core/config.py` 的 Settings 类，添加 ANTHROPIC_API_KEY, LLM_PROVIDER, LLM_MODEL, OPENVIKING_DATA_PATH, REPOS_BASE_PATH, MAX_FILES_TO_REVIEW 字段及默认值

## 3. 状态与数据模型

- [x] 3.1 创建 `app/schemas/state.py`：定义 InlineComment, FileReviewResult, SecurityFinding, PRReviewState TypedDict
- [x] 3.2 创建 `app/schemas/api.py`：定义 ManualReviewRequest, ReviewResponse, WebhookPayload Pydantic 模型

## 4. LangGraph 工作流

- [x] 4.1 创建 `app/agents/nodes.py`：实现 9 个 stub 节点函数（fetch_pr_metadata, load_context, smart_filter, check_incremental, run_security_scan, review_files, synthesize, post_review, persist_results），每个返回其负责的状态字段的默认值
- [x] 4.2 创建 `app/agents/graph.py`：构建 9 节点顺序 StateGraph，编译为 review_graph 模块级单例

## 5. API 端点

- [x] 5.1 创建 `app/api/webhook.py`：实现 POST /webhook/github 端点，包含签名验证、payload 解析、后台触发 review graph
- [x] 5.2 创建 `app/api/review.py`：实现 POST /review（手动触发）和 GET /review/{review_id}（状态查询）端点，使用内存字典追踪 review 状态
- [x] 5.3 创建 `app/api/__init__.py`：合并 webhook 和 review router 为统一 router

## 6. 应用入口整合

- [x] 6.1 修改 `app/main.py`：挂载 API router，确保 /health、/webhook/github、/review、/review/{review_id} 均可访问

## 7. 验证

- [x] 7.1 启动 FastAPI 服务，确认所有端点可访问（GET /health, POST /review, GET /review/{id}）
- [x] 7.2 发送手动 review 请求，确认 graph 能 stub 执行并返回 review_id
