from pydantic import BaseModel


class ManualReviewRequest(BaseModel):
    repo_full_name: str
    pr_number: int


class ReviewResponse(BaseModel):
    review_id: str
    status: str = "pending"  # "pending" | "running" | "completed" | "failed"
    summary: str = ""
    comment_count: int = 0


class WebhookPayload(BaseModel):
    action: str
    number: int = 0
    pull_request: dict = {}
    repository: dict = {}
