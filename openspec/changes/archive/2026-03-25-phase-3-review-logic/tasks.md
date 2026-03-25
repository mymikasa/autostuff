## 1. Prompt 模块

- [x] 1.1 创建 `app/prompts/review.py`：实现 `build_file_review_prompt(file_path, file_content, diff, review_rules, security_findings)` 函数，构建单文件 review prompt，要求 LLM 输出结构化 JSON（path/line/category/severity/body），支持大文件截断
- [x] 1.2 创建 `app/prompts/summary.py`：实现 `build_summary_prompt(all_comments, pr_title, pr_body)` 函数，构建汇总 prompt，生成整体评价和 review 结论

## 2. 文件筛选

- [x] 2.1 创建 `app/tools/file_classifier.py`：实现 `score_file(file_info, all_changed_files)` 评分函数和 `classify_files(changed_files, max_files)` 筛选函数，按规则评分（代码文件+3、改动>50行+2、安全敏感路径+2 等）并分为 high/medium/skip 三级

## 3. 安全扫描

- [x] 3.1 创建 `app/services/security_service.py`：实现 `SecurityService` 类，包含 `run_bandit(files, repo_path)` 和 `run_semgrep(files, repo_path)` 方法，通过 asyncio subprocess 调用工具并解析 JSON 输出
- [x] 3.2 实现 `scan_files(changed_files, repo_path)` 方法：并发运行 Bandit + Semgrep，合并结果为 SecurityFinding 列表，处理工具未安装和超时情况

## 4. 节点实现

- [x] 4.1 实现 `smart_filter` 节点：调用 `classify_files`，填充 `file_priority`、`files_to_review`、`files_skipped`
- [x] 4.2 实现 `run_security_scan` 节点：调用 `SecurityService.scan_files`，填充 `security_findings`
- [x] 4.3 实现 `review_files` 节点：使用 asyncio.Semaphore(5) 并发调用 LLM 审查每个文件，使用 `build_file_review_prompt` 构建 prompt，解析 JSON 响应为 InlineComment 列表
- [x] 4.4 实现 `synthesize` 节点：聚合 file_reviews 到 inline_comments（按 path+line+category 去重，保留高 severity），调用 `build_summary_prompt` 生成 summary，根据 severity 规则决定 review_event

## 5. 集成验证

- [x] 5.1 确保所有新模块的 `__init__.py` 导出正确，nodes.py 的 import 路径无误
- [x] 5.2 端到端冒烟测试：启动服务，对测试 PR 调用 `/review`，验证 LLM 生成的 inline comments 和 summary 非空且格式正确
