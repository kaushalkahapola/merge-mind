from typing import List, Optional
import logging
from app.models.schemas import ConflictBlock, ClassifiedConflict, ConflictClass
from app.classifier.rules.base import Rule

logger = logging.getLogger(__name__)


class Classifier:
    """
    Orchestrates the classification rules and applies them in priority order.
    """

    def __init__(self, rules: Optional[List[Rule]] = None):
        # Sort rules by priority (lower priority number runs first)
        self.rules = sorted(rules or [], key=lambda r: r.priority)

    def classify_block(self, block: ConflictBlock) -> ClassifiedConflict:
        """
        Classifies a single conflict block by running it through all registered rules.
        """
        for rule in self.rules:
            try:
                if rule.match(block):
                    logger.debug(f"Block {block.index} matched rule: {rule.name}")
                    return ClassifiedConflict(
                        block=block,
                        conflict_class=rule.conflict_class,
                        confidence=1.0
                        if rule.resolve(block)
                        else 0.5,  # Placeholder confidence logic
                        resolution=rule.resolve(block),
                        reason=rule.get_reason(block),
                    )
            except Exception as e:
                logger.error(f"Error running rule {rule.name}: {e}")
                continue

        # Fallback if no rule matches
        return ClassifiedConflict(
            block=block,
            conflict_class=ConflictClass.UNKNOWN,
            confidence=0.0,
            resolution=None,
            reason="No classification rules matched this conflict.",
        )

    def classify_all(self, blocks: List[ConflictBlock]) -> List[ClassifiedConflict]:
        """
        Classifies a list of conflict blocks.
        """
        return [self.classify_block(block) for block in blocks]
