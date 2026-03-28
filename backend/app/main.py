import logging
import time
import textwrap
from typing import List, Optional
from fastapi import FastAPI, Request, status, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.models.schemas import (
    ConflictBlock,
    ParseRequest,
    ClassifiedConflict,
    AIResolutionResponse,
    AIResolutionRequest,
)
from app.parser.conflict_parser import parse_conflicts
from app.parser.ast_parser import parse_with_stdlib
from app.classifier.classifier import Classifier
from app.resolver.ai_client import AIClient

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="MergeMinD Backend", version="0.1.0")

# Middleware for CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["vscode-webview://*", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = (time.time() - start_time) * 1000
    logger.info(
        f"Method: {request.method} Path: {request.url.path} Duration: {process_time:.2f}ms Status: {response.status_code}"
    )
    return response


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Global exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"message": "An internal server error occurred", "detail": str(exc)},
    )


@app.get("/health")
async def health():
    return {"status": "ok", "service": "mergemind-backend", "timestamp": time.time()}


@app.post("/parse", response_model=List[ConflictBlock])
async def parse_file(request: ParseRequest):
    """
    Parses file content and extracts conflict blocks with basic AST validation.
    """
    try:
        blocks = parse_conflicts(request.file_content)

        # Add basic AST validity info
        for block in blocks:
            # Check ours
            ours_info = parse_with_stdlib(textwrap.dedent(block.ours_raw))
            block.ours_ast_valid = ours_info.is_valid

            # Check theirs
            theirs_info = parse_with_stdlib(textwrap.dedent(block.theirs_raw))
            block.theirs_ast_valid = theirs_info.is_valid

        return blocks
    except Exception as e:
        logger.error(f"Error parsing file: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/classify", response_model=List[ClassifiedConflict])
async def classify_conflicts(blocks: List[ConflictBlock]):
    """
    Classifies a list of conflict blocks using the rule engine.
    """
    try:
        classifier = Classifier()
        results = classifier.classify_all(blocks)
        return results
    except Exception as e:
        logger.error(f"Error classifying conflicts: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/resolve/full", response_model=List[ClassifiedConflict])
async def resolve_full(request: ParseRequest):
    """
    Convenience endpoint: Parse + Classify in one shot.
    """
    try:
        # 1. Parse
        blocks = parse_conflicts(request.file_content)
        for block in blocks:
            # We use dedent here because conflict blocks within functions/classes
            # will have leading indentation that makes them invalid as standalone modules.
            block.ours_ast_valid = parse_with_stdlib(
                textwrap.dedent(block.ours_raw)
            ).is_valid
            block.theirs_ast_valid = parse_with_stdlib(
                textwrap.dedent(block.theirs_raw)
            ).is_valid

        # 2. Classify
        classifier = Classifier()
        results = classifier.classify_all(blocks)
        return results
    except Exception as e:
        logger.error(f"Error in full resolution pipeline: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/resolve/ai", response_model=AIResolutionResponse)
async def resolve_with_ai(request: AIResolutionRequest):
    """
    Resolves a structural or unknown conflict using an AI provider.
    """
    try:
        # User-provided API key and base_url are used per-request
        client = AIClient(api_key=request.api_key, base_url=request.base_url)
        response = client.resolve_conflict(request)
        return response
    except Exception as e:
        logger.error(f"Error in AI resolution: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=7878)
