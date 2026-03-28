from typing import Optional
from app.models.schemas import ConflictBlock, ConflictClass
from app.classifier.rules.base import Rule


class IdenticalRule(Rule):
    """
    Matches if both sides are identical after stripping whitespace.
    """

    @property
    def name(self) -> str:
        return "IDENTICAL"

    @property
    def priority(self) -> int:
        return 1

    @property
    def conflict_class(self) -> ConflictClass:
        return ConflictClass.IDENTICAL

    def match(self, block: ConflictBlock) -> bool:
        """
        Strips whitespace and compares raw strings.
        """
        ours = block.ours_raw.strip()
        theirs = block.theirs_raw.strip()
        return ours == theirs

    def resolve(self, block: ConflictBlock) -> Optional[str]:
        """
        Returns one of the identical sides.
        """
        # If they match after strip, we can return either side.
        # But let's return ours_raw as is, or theirs_raw as is.
        # Often it is better to return the one that is already formatted.
        return block.ours_raw

    def get_reason(self, block: ConflictBlock) -> str:
        return (
            "Both sides made identical changes (ignoring leading/trailing whitespace)."
        )
