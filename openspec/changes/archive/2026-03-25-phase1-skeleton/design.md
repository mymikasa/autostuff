## Context

项目当前状态：FastAPI 入口 (`app/main.py`) 只有 health check 端点，`app/core/config.py` 有基础配置。`agents/`, `tools/`, `prompts/`, `schemas/`, `services/`, `api/` 目录均为空。

Phase 1 的目标是用 stub 实现搭建完整骨架，让 Webhook/API 触发 → LangGraph 状态机流转 → 返回结果 的链路可运行。所有节点返回硬编码数据，不接入真实 GitHub API、LLM 或 OpenViking。

## Goals / Non-Goals

**Goals:**
- 定义完整的 `PRReviewState` 数据契约，后续 phase 只需替换节点实现
- 9 节点 LangGraph 图可编译并执行，stub 节点正确传递状态
- Webhook 和手动 API 端点可接收请求并触发图执行
- 所有 Python 包结构正确，import 链路通畅
- 新增依赖可安装

**Non-Goals:**
- 真实 GitHub API 调用（Phase 2）
- 真实 LLM 调用（Phase 3）
- OpenViking 集成（Phase 4）
- 安全扫描工具集成（Phase 3）
- Docker 部署（Phase 5）
- 错误处理和重试逻辑（Phase 5）
- 测试（Phase 5）

## Decisions

### 1. LangGraph 状态使用 TypedDict 而非 Pydantic BaseModel

**选择**: `TypedDict`
**理由**: LangGraph 的 `StateGraph` 原生支持 TypedDict，状态更新通过 partial dict merge 实现。Pydantic 在这里增加了不必要的验证开销，且 LangGraph 的 reducer 机制与 TypedDict 配合更自然。API 层的请求/响应仍用 Pydantic。

### 2. Webhook 使用 BackgroundTask 而非同步处理

**选择**: FastAPI `BackgroundTasks` 处理 review，Webhook 立即返回 202
**理由**: GitHub Webhook 有 10 秒超时限制，review 流程远超此时间。后续 Phase 可考虑切换到 Celery/Redis 队列，但 Phase 1 用 BackgroundTask 足够。
**替代方案**: asyncio.create_task（不够可靠，无法追踪状态）

### 3. Stub 节点返回符合类型的最小数据

**选择**: 每个 stub 节点返回该节点负责的状态字段，填充空列表/空字符串/默认值
**理由**: 确保图执行不会因缺少字段而失败，同时让后续 phase 替换实现时只需改函数体。

### 4. Review 状态追踪使用内存字典

**选择**: 模块级 `dict` 存储 review ID → 状态映射
**理由**: Phase 1 只需验证端到端链路，内存存储最简单。后续可替换为数据库。

### 5. API 路由组织

**选择**: `webhook.py` 和 `review.py` 分别作为独立 router，在 `api/__init__.py` 中合并为一个 `router`，由 `main.py` 挂载
**理由**: 保持路由按功能模块分离，符合项目已有的目录结构设计。

## Risks / Trade-offs

- **[Stub 与真实实现的契约漂移]** → 在 `PRReviewState` 中为每个字段添加注释说明由哪个节点负责写入，作为文档化约束
- **[BackgroundTask 无持久化]** → Phase 1 可接受，进程重启丢失状态。Phase 5 需替换为持久化方案
- **[LangGraph 版本兼容性]** → 锁定 `langgraph` 版本，避免 API 变更导致图构建失败
