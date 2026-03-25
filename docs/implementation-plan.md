# GitHub PR Review Agent - Implementation Plan

## Context

构建一个基于 LangGraph + FastAPI 的 GitHub PR Review Agent。项目已有骨架结构（空的 `app/agents/`, `app/tools/`, `app/prompts/`, `app/schemas/`, `app/services/`, `app/api/` 目录），需要实现完整的 review 工作流。

**核心需求：** 自动或手动触发对 GitHub PR 的多维度代码审查（质量/安全/风格/性能），使用 OpenViking 存储审查记忆和代码库知识，支持增量 review，结果以 GitHub Review + inline comment 形式发布。

## 决策摘要

| 决策项 | 选择 |
|--------|------|
| 触发方式 | Webhook 自动 + 手动 API |
| 输出形式 | GitHub Review API (inline comments + summary) |
| Review 维度 | 代码质量/bug、安全漏洞、代码风格、性能 |
| 上下文范围 | 整个仓库感知（预配置本地仓库） |
| LLM | 可配置多种（OpenAI/Anthropic），保持 LangGraph |
| 大 PR 策略 | 智能筛选高风险文件 |
| 记忆存储 | OpenViking（历史 review + 代码库知识库） |
| 代码规范 | .review.md（Markdown 自然语言） |
| 安全扫描 | 集成外部工具（Bandit/Semgrep）+ LLM 汇总 |
| Agent 复杂度 | 多步骤 LangGraph 状态机 |
| 部署 | Docker 容器化 |

## 关于 OpenViking

OpenViking **不是传统向量数据库**，而是字节跳动的 agent-native 上下文数据库，采用文件系统范式管理资源：

```python
import openviking as ov

client = ov.OpenViking(path="./data")
client.initialize()

# 添加资源（URL/文件/目录）
res = client.add_resource(path="/path/to/repo")
# 文件系统操作：ls, read, glob, grep
# 语义搜索：find(), search()
# 分层抽象：abstract() (L0), overview() (L1), read() (L2)
```

安装: `pip install openviking --upgrade`，需配置 `~/.openviking/ov.conf`（embedding provider + VLM provider）。

## LangGraph 工作流

```
[entry]
   │
   ▼
fetch_pr_metadata    ── 从 GitHub 获取 PR 信息、diff、文件列表
   │
   ▼
load_context         ── 读取 .review.md 规则，从 OpenViking 查询代码库知识
   │
   ▼
smart_filter         ── 对文件按风险评分排序，筛选需 review 的文件
   │
   ▼
check_incremental    ── 查询 OpenViking 中已有 review 记录，跳过未变更文件
   │
   ▼
run_security_scan    ── 运行 Bandit + Semgrep，收集安全扫描结果
   │
   ▼
review_files         ── LLM 逐文件审查（并发批处理，每批 5 个）
   │
   ▼
synthesize           ── 合并所有 comment，去重，生成总结，决定 review 结论
   │
   ▼
post_review          ── 调用 GitHub Review API 发布（一次性原子提交）
   │
   ▼
persist_results      ── 将 review 结果和知识存入 OpenViking
   │
  [end]
```

## 状态定义

文件: `app/schemas/state.py`

```python
class InlineComment(TypedDict):
    path: str
    line: int           # diff position
    side: str           # "RIGHT"
    body: str
    category: str       # "bug" | "security" | "style" | "performance"
    severity: str       # "critical" | "warning" | "suggestion"

class PRReviewState(TypedDict):
    # Input
    repo_full_name: str
    pr_number: int
    base_sha: str
    head_sha: str
    repo_local_path: str

    # PR Metadata
    pr_title: str
    pr_body: str
    changed_files: list[dict]
    diff_text: str

    # Context
    review_rules: str
    codebase_knowledge: list[str]

    # Filtering
    file_priority: list[dict]
    files_to_review: list[str]
    files_skipped: list[str]

    # Incremental
    previously_reviewed: dict
    files_needing_review: list[str]

    # Security
    security_findings: list[dict]

    # Review results
    file_reviews: list[dict]
    inline_comments: list[InlineComment]
    summary: str
    review_event: str  # "APPROVE" | "REQUEST_CHANGES" | "COMMENT"

    # Output
    github_review_id: Optional[int]
    error: Optional[str]
```

## 文件结构与职责

### Schemas (`app/schemas/`)
| 文件 | 职责 |
|------|------|
| `state.py` | `PRReviewState`, `InlineComment`, `FileReviewResult`, `SecurityFinding` |
| `api.py` | Pydantic 模型: `ManualReviewRequest`, `ReviewResponse`, `WebhookPayload` |

### Config (`app/core/config.py`) - 扩展现有
新增字段: `ANTHROPIC_API_KEY`, `LLM_PROVIDER`, `LLM_MODEL`, `OPENVIKING_DATA_PATH`, `REPOS_BASE_PATH`, `MAX_FILES_TO_REVIEW`

### Services (`app/services/`)
| 文件 | 职责 |
|------|------|
| `github_service.py` | PyGithub 封装：获取 PR 详情、diff、文件列表；发布 Review（`create_review()`） |
| `git_service.py` | 本地 git 操作：`git fetch` + checkout，读取文件内容 |
| `llm_service.py` | LLM 工厂：根据 `LLM_PROVIDER` 返回 `ChatOpenAI` 或 `ChatAnthropic` |
| `openviking_service.py` | OpenViking 客户端封装：管理两个资源空间——review 历史和代码库知识 |
| `security_service.py` | 运行 Bandit + Semgrep 子进程，解析 JSON 输出 |

### Tools (`app/tools/`)
| 文件 | 职责 |
|------|------|
| `diff_parser.py` | 解析 unified diff，映射文件行号到 GitHub diff position |
| `file_classifier.py` | 智能筛选：基于规则评分（文件类型/改动量/安全敏感路径/自动生成等） |
| `content_hasher.py` | SHA-256 内容哈希，用于增量 review 缓存键 |

### Prompts (`app/prompts/`)
| 文件 | 职责 |
|------|------|
| `review.py` | 构建单文件 review prompt（文件内容 + diff + 规则 + 知识 + 安全发现） |
| `summary.py` | 构建汇总 prompt，生成整体评价和 review 结论 |

### Agent (`app/agents/`)
| 文件 | 职责 |
|------|------|
| `graph.py` | 构建 LangGraph StateGraph，添加 9 个节点，编译图 |
| `nodes.py` | 9 个节点函数的实现 |

### API (`app/api/`)
| 文件 | 职责 |
|------|------|
| `webhook.py` | `POST /webhook/github` - 验证签名，解析 payload，后台启动 review |
| `review.py` | `POST /review` - 手动触发；`GET /review/{id}` - 查询状态 |

## 智能筛选逻辑 (`file_classifier.py`)

评分规则：
- +3: 代码文件（.py, .js, .ts, .go 等）
- +2: 改动 > 50 行
- +2: 安全敏感路径（auth, crypto, password, token, payment, middleware）
- +1: API 路由、数据库模型、序列化相关
- -3: 自动生成文件（lock, .min.js, vendor/）
- -3: 纯文档文件（.md, .txt）
- -2: 仅测试文件且同目录无代码变更

score >= 4 → high（必须 review），>= 1 → medium（预算内 review），< 1 → skip

## OpenViking 集成策略

利用 OpenViking 的文件系统范式管理两类资源：

**1. Review 历史（增量 review）**
- 每次 review 完成后，将结果存为 OpenViking 资源
- 使用 `find()` 语义搜索匹配历史 review
- 通过 content hash 精确匹配未变更文件，跳过重复 review

**2. 代码库知识（上下文增强）**
- 将仓库代码作为资源添加到 OpenViking
- 使用分层抽象：`abstract()` 获取架构概览，`find()` 检索相关模块知识
- review 时查询与当前 PR 相关的知识片段，提供给 LLM 作为上下文

## 实现顺序

### Phase 1: 骨架（端到端可运行，使用 stub）
1. `app/schemas/state.py` + `app/schemas/api.py`
2. 扩展 `app/core/config.py`
3. `app/agents/nodes.py`（stub 实现）
4. `app/agents/graph.py`
5. `app/api/webhook.py` + `app/api/review.py`
6. 接入 `app/main.py`
7. 所有 `__init__.py`

### Phase 2: 核心服务
8. `app/services/github_service.py`
9. `app/services/git_service.py`
10. `app/services/llm_service.py`
11. `app/tools/diff_parser.py`
12. 实现 `fetch_pr_metadata`, `post_review` 节点

### Phase 3: Review 逻辑
13. `app/prompts/review.py` + `app/prompts/summary.py`
14. `app/tools/file_classifier.py`
15. 实现 `smart_filter`, `review_files`, `synthesize` 节点
16. `app/services/security_service.py`
17. 实现 `run_security_scan` 节点

### Phase 4: OpenViking 集成
18. `app/services/openviking_service.py`
19. `app/tools/content_hasher.py`
20. 实现 `load_context`, `check_incremental`, `persist_results` 节点

### Phase 5: 加固与部署
21. 节点错误处理（设置 `state["error"]` 并短路）
22. `Dockerfile` + `docker-compose.yml`
23. `tests/` 测试

## 新增依赖

```
"langchain-anthropic",
"langchain-community",
"openviking",
"bandit",
```

## 验证方式

1. **Phase 1 完成后**：启动 FastAPI 服务，`POST /review` 返回 stub 数据
2. **Phase 2 完成后**：对真实 PR 调用 API，确认能获取 diff 并在 GitHub 上发布 review comment
3. **Phase 3 完成后**：验证 LLM 生成的 review 质量，检查 inline comment 定位是否准确
4. **Phase 4 完成后**：连续 review 同一 PR 两次，验证第二次跳过未变更文件
5. **Phase 5 完成后**：`docker-compose up` 启动完整服务，通过 webhook 端到端测试
