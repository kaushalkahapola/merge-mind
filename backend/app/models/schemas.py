from pydantic import BaseModel, Field
from enum import Enum
from typing import Optional, List


class ConflictClass(str, Enum):
    IDENTICAL = "IDENTICAL"  # safe, auto-resolve
    WHITESPACE_ONLY = "WHITESPACE_ONLY"  # safe, auto-resolve
    IMPORT_ADD = "IMPORT_ADD"  # safe, auto-resolve
    COMMENT_ONLY = "COMMENT_ONLY"  # safe, auto-resolve
    ADDITIVE = "ADDITIVE"  # safe, auto-resolve
    STRUCTURAL = "STRUCTURAL"  # risky, send to AI
    UNKNOWN = "UNKNOWN"  # risky, send to AI


class ConflictBlock(BaseModel):
    index: int
    start_line: int
    end_line: int
    ours_raw: str
    theirs_raw: str
    base_raw: Optional[str] = None  # only in 3-way merge
    ours_ast_valid: bool = False
    theirs_ast_valid: bool = False


class ClassifiedConflict(BaseModel):
    block: ConflictBlock
    conflict_class: ConflictClass
    confidence: float = Field(ge=0.0, le=1.0)  # 0.0 - 1.0
    resolution: Optional[str] = None  # set if auto-resolvable
    reason: str  # human-readable explanation


class AIResolutionRequest(BaseModel):
    conflict: ClassifiedConflict
    file_context: str  # ±30 lines around conflict
    provider: Optional[str] = "openai"  # kept for legacy/logic
    model: str = "gpt-4o"
    api_key: str
    base_url: Optional[str] = None


class AIResolutionResponse(BaseModel):
    resolution: str
    explanation: str
    confidence: float = Field(ge=0.0, le=1.0)


class ParseRequest(BaseModel):
    file_content: str
    file_path: Optional[str] = "unknown.py"
