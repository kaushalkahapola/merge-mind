from typing import Optional
from app.models.schemas import ConflictBlock, ConflictClass
from app.classifier.rules.base import Rule


class UnknownRule(Rule):
    """
    Fallback rule that matches anything.
    It should always have the lowest priority.
    """

    @property
    def name(self) -> str:
        return "UNKNOWN"

    @property
    def priority(self) -> int:
        return 999  # Lowest priority

    @property
    def conflict_class(self) -> ConflictClass:
        return ConflictClass.UNKNOWN

    def match(self, block: ConflictBlock) -> bool:
        return True

    def resolve(self, block: ConflictBlock) -> Optional[str]:
        return None

    def get_reason(self, block: ConflictBlock) -> str:
        if not block.ours_ast_valid or not block.theirs_ast_valid:
            return "AST parsing failed on one or both sides. Structural reasoning is not possible."
        return "Conflict structure is non-standard or too complex for rule-based resolution."
