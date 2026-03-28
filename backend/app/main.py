import logging
import time
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import List

from app.models.schemas import (
    ConflictBlock,
    ClassifiedConflict,
    AIResolutionRequest,
    AIResolutionResponse,
)

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mergemind")

app = FastAPI(title="MergeMinD Backend")

# CORS Configuration
# For local development, allow localhost:3000 (standard for extensions)
# and potentially other ports if needed.
origins = [
    "http://localhost",
    "http://localhost:3000",
    "vscode-webview://*",  # VS Code webview
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request/Response Logging Middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    duration = time.time() - start_time
    logger.info(
        f"{request.method} {request.url.path} - Status: {response.status_code} - Duration: {duration:.4f}s"
    )
    return response


# Exception Handling
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Global exception handler caught: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"message": "An internal server error occurred", "detail": str(exc)},
    )


@app.get("/health")
async def health_check():
    return {"status": "ok", "timestamp": time.time()}


# Placeholder endpoints for Phase 7, 16, 20
@app.post("/parse", response_model=List[ConflictBlock])
async def parse_conflicts(request: dict):
    # TODO: Implement Phase 4 & Phase 7
    return []


@app.post("/classify", response_model=List[ClassifiedConflict])
async def classify_conflicts(blocks: List[ConflictBlock]):
    # TODO: Implement Phase 8-16
    return []


@app.post("/resolve/ai", response_model=AIResolutionResponse)
async def resolve_with_ai(request: AIResolutionRequest):
    # TODO: Implement Phase 17-20
    return AIResolutionResponse(
        resolution="", explanation="Not implemented yet", confidence=0.0
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=7878)
