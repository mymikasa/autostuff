import hashlib
import hmac
import uuid

from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Request

from app.api._state import reviews
from app.core.config import settings

router = APIRouter()


def _verify_signature(payload: bytes, signature: str | None) -> bool:
    if not signature or not settings.GITHUB_WEBHOOK_SECRET:
        return False
    expected = "sha256=" + hmac.new(
        settings.GITHUB_WEBHOOK_SECRET.encode(),
        payload,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


async def _run_review(review_id: str, repo_full_name: str, pr_number: int, base_sha: str, head_sha: str):
    from app.agents.graph import review_graph

    reviews[review_id]["status"] = "running"
    try:
        initial_state = {
            "repo_full_name": repo_full_name,
            "pr_number": pr_number,
            "base_sha": base_sha,
            "head_sha": head_sha,
            "repo_local_path": "",
        }
        result = await review_graph.ainvoke(initial_state)
        reviews[review_id].update({
            "status": "completed",
            "summary": result.get("summary", ""),
            "comment_count": len(result.get("inline_comments", [])),
        })
    except Exception as e:
        reviews[review_id].update({"status": "failed", "summary": str(e)})


@router.post("/webhook/github", status_code=202)
async def github_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_hub_signature_256: str | None = Header(None),
):
    payload = await request.body()

    if not _verify_signature(payload, x_hub_signature_256):
        raise HTTPException(status_code=403, detail="Invalid signature")

    data = await request.json()
    action = data.get("action", "")

    if action not in ("opened", "synchronize"):
        return {"message": f"Ignored action: {action}"}

    pr = data.get("pull_request", {})
    repo = data.get("repository", {})

    review_id = str(uuid.uuid4())
    reviews[review_id] = {"status": "pending", "summary": "", "comment_count": 0}

    background_tasks.add_task(
        _run_review,
        review_id,
        repo.get("full_name", ""),
        pr.get("number", 0),
        pr.get("base", {}).get("sha", ""),
        pr.get("head", {}).get("sha", ""),
    )

    return {"review_id": review_id}
