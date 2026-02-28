"""FastAPI application entrypoint."""

import uvicorn
from fastapi import FastAPI

from agent.api.router import router
from agent.config import settings

app = FastAPI(
    title="Whistler Agent API",
    description="dbt Development Agent Service",
    version="0.1.0",
)

app.include_router(router, prefix="/api/v1")


@app.get("/api/v1/health")
async def health():
    return {"status": "ok"}


def main():
    uvicorn.run(
        "agent.main:app",
        host=settings.host,
        port=settings.port,
        reload=True,
    )


if __name__ == "__main__":
    main()
