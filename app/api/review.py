import uuid

from fastapi import APIRouter, BackgroundTasks, HTTPException

from app.api._state import reviews
from app.schemas.api import ManualReviewRequest, ReviewResponse

router = APIRouter()


async def _run_review(review_id: str, repo_full_name: str, pr_number: int):
    from app.agents.graph import review_graph

    reviews[review_id]["status"] = "running"
    try:
        initial_state = {
            "repo_full_name": repo_full_name,
            "pr_number": pr_number,
            "base_sha": "",
            "head_sha": "",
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


@router.post("/review", status_code=202, response_model=ReviewResponse)
async def trigger_review(req: ManualReviewRequest, background_tasks: BackgroundTasks):
    review_id = str(uuid.uuid4())
    reviews[review_id] = {"status": "pending", "summary": "", "comment_count": 0}

    background_tasks.add_task(_run_review, review_id, req.repo_full_name, req.pr_number)

    return ReviewResponse(review_id=review_id)


@router.get("/review/{review_id}", response_model=ReviewResponse)
async def get_review_status(review_id: str):
    if review_id not in reviews:
        raise HTTPException(status_code=404, detail="Review not found")

    r = reviews[review_id]
    return ReviewResponse(
        review_id=review_id,
        status=r["status"],
        summary=r["summary"],
        comment_count=r["comment_count"],
    )
