import re
from typing import Optional
from app.models.schemas import ConflictBlock, ConflictClass
from app.classifier.rules.base import Rule


class WhitespaceOnlyRule(Rule):
    """
    Matches if both sides are identical after normalizing all whitespace.
    (Normalizing means replacing multiple whitespace chars with a single space,
    and stripping leading/trailing whitespace).
    """

    @property
    def name(self) -> str:
        return "WHITESPACE_ONLY"

    @property
    def priority(self) -> int:
        return 2

    @property
    def conflict_class(self) -> ConflictClass:
        return ConflictClass.WHITESPACE_ONLY

    def _normalize(self, text: str) -> str:
        # Replace any sequence of whitespace with a single space
        return re.sub(r"\s+", " ", text).strip()

    def match(self, block: ConflictBlock) -> bool:
        """
        Normalizes all whitespace and compares.
        """
        # If they were identical after just stripping, IdenticalRule (priority 1)
        # should have caught it. This catches more complex reformatting.
        return self._normalize(block.ours_raw) == self._normalize(block.theirs_raw)

    def resolve(self, block: ConflictBlock) -> Optional[str]:
        """
        Pick one side. In a real implementation, we would detect
        the project's style from surrounding lines.
        For now, we prefer 'ours' as a default.
        """
        return block.ours_raw

    def get_reason(self, block: ConflictBlock) -> str:
        return "Changes are whitespace-only (reformatting)."
