import re
import textwrap
from typing import Optional
from app.models.schemas import ConflictBlock, ConflictClass
from app.classifier.rules.base import Rule


class WhitespaceOnlyRule(Rule):
    """
    Matches if both sides are identical after normalizing all whitespace.
    """

    @property
    def name(self) -> str:
        return "WHITESPACE_ONLY"

    @property
    def priority(self) -> int:
        return 3

    @property
    def conflict_class(self) -> ConflictClass:
        return ConflictClass.WHITESPACE_ONLY

    def _normalize(self, text: str) -> str:
        # Use dedent first to normalize leading whitespace across blocks
        dedented = textwrap.dedent(text)
        # Replace any sequence of whitespace with a single space
        return re.sub(r"\s+", " ", dedented).strip()

    def match(self, block: ConflictBlock) -> bool:
        """
        Normalizes all whitespace and compares.
        """
        return self._normalize(block.ours_raw) == self._normalize(block.theirs_raw)

    def resolve(self, block: ConflictBlock) -> Optional[str]:
        """
        For now, we prefer 'ours' as a default.
        """
        return block.ours_raw

    def get_reason(self, block: ConflictBlock) -> str:
        return "Changes are whitespace-only (reformatting)."
