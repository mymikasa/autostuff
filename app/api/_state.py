# In-memory review status tracking.
# Keys are review_id (str), values are dicts with status/summary/comment_count.
reviews: dict[str, dict] = {}
