from fastapi import FastAPI
from app.api import router as api_router

app = FastAPI(title="GitHub PR Review Agent")

app.include_router(api_router)

@app.get("/health")
async def health_check():
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=9898)
