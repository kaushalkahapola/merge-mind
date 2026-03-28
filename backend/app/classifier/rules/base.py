from abc import ABC, abstractmethod
from typing import Optional
from app.models.schemas import ConflictBlock, ClassifiedConflict, ConflictClass


class Rule(ABC):
    """
    Abstract base class for all conflict classification rules.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """The human-readable name of the rule."""
        pass

    @property
    @abstractmethod
    def priority(self) -> int:
        """The execution priority (lower numbers run first)."""
        pass

    @property
    @abstractmethod
    def conflict_class(self) -> ConflictClass:
        """The classification this rule returns if matched."""
        pass

    @abstractmethod
    def match(self, block: ConflictBlock) -> bool:
        """
        Determines if the conflict block matches this rule.
        """
        pass

    def resolve(self, block: ConflictBlock) -> Optional[str]:
        """
        Optionally provides an automatic resolution if matched.
        Default is None, meaning no auto-resolution.
        """
        return None

    def get_reason(self, block: ConflictBlock) -> str:
        """
        Returns a human-readable reason for the classification.
        """
        return f"Matched rule: {self.name}"
