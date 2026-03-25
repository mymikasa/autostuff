## 1. GitHub Service

- [x] 1.1 Create `app/services/github_service.py` with `GitHubService` class: init with token, expose `get_pr_details(repo_full_name, pr_number)` returning PR title, body, changed files, and diff text
- [x] 1.2 Add `post_review(repo_full_name, pr_number, summary, event, comments)` method to `GitHubService`: create atomic GitHub Review via `PullRequest.create_review()`, skip invalid positions with warning log

## 2. Git Local Service

- [x] 2.1 Create `app/services/git_service.py` with `GitService` class: `checkout_pr(repo_path, head_sha)` does `fetch --all` + checkout, raises `FileNotFoundError` if path missing
- [x] 2.2 Add `read_file_at_commit(repo_path, commit_sha, file_path)` to `GitService`: uses `git show` to read file content without changing worktree, returns `None` if file doesn't exist

## 3. LLM Factory

- [x] 3.1 Create `app/services/llm_service.py` with `get_llm()` factory: returns `ChatOpenAI` or `ChatAnthropic` based on `settings.LLM_PROVIDER`, validates API key presence, raises `ValueError` for unsupported provider

## 4. Diff Parser

- [x] 4.1 Create `app/tools/diff_parser.py` with `parse_diff(diff_text)`: parse unified diff into list of per-file structures with path and hunks
- [x] 4.2 Add `get_diff_position(parsed_diff, file_path, line_number)` to diff_parser: map (file, line) to GitHub diff position integer, return `None` if not found

## 5. Wire Nodes to Services

- [x] 5.1 Implement `fetch_pr_metadata` node in `app/agents/nodes.py`: call `GitHubService.get_pr_details()` and `GitService.checkout_pr()`, populate state with real PR data, set `error` on failure
- [x] 5.2 Implement `post_review` node in `app/agents/nodes.py`: call `GitHubService.post_review()` with state's inline_comments, summary, and review_event, return real `github_review_id`

## 6. Verification

- [x] 6.1 Manual end-to-end test: start FastAPI server, `POST /review` with a real repo/PR, verify GitHub receives the review with correct summary
