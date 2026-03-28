import pytest
from app.models.schemas import (
    ConflictClass,
    ConflictBlock,
    ClassifiedConflict,
    AIResolutionRequest,
    AIResolutionResponse,
)


def test_conflict_block_serialization():
    block = ConflictBlock(
        index=0,
        start_line=10,
        end_line=20,
        ours_raw="print('hello')",
        theirs_raw="print('world')",
        ours_ast_valid=True,
        theirs_ast_valid=True,
    )
    data = block.model_dump()
    assert data["index"] == 0
    assert data["start_line"] == 10
    assert data["ours_raw"] == "print('hello')"
    assert data["base_raw"] is None


def test_classified_conflict_serialization():
    block = ConflictBlock(
        index=0,
        start_line=10,
        end_line=20,
        ours_raw="print('hello')",
        theirs_raw="print('world')",
    )
    classified = ClassifiedConflict(
        block=block,
        conflict_class=ConflictClass.IDENTICAL,
        confidence=1.0,
        reason="Test reason",
    )
    data = classified.model_dump()
    assert data["conflict_class"] == "IDENTICAL"
    assert data["confidence"] == 1.0


def test_invalid_confidence():
    from pydantic import ValidationError

    block = ConflictBlock(
        index=0, start_line=10, end_line=20, ours_raw="a", theirs_raw="b"
    )
    with pytest.raises(ValidationError):
        ClassifiedConflict(
            block=block,
            conflict_class=ConflictClass.IDENTICAL,
            confidence=1.5,
            reason="oops",
        )
