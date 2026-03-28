from typing import List, Optional
import logging
from app.models.schemas import ConflictBlock, ClassifiedConflict, ConflictClass
from app.classifier.rules.base import Rule
from app.classifier.rules.identical import IdenticalRule
from app.classifier.rules.whitespace import WhitespaceOnlyRule
from app.classifier.rules.comment_only import CommentOnlyRule
from app.classifier.rules.import_add import ImportAddRule
from app.classifier.rules.additive import AdditiveRule
from app.classifier.rules.structural import StructuralRule
from app.classifier.rules.unknown import UnknownRule

logger = logging.getLogger(__name__)


class Classifier:
    """
    Orchestrates the classification rules and applies them in priority order.
    """

    def __init__(self, rules: Optional[List[Rule]] = None):
        if rules is None:
            # Register all standard rules in default priority order
            rules = [
                IdenticalRule(),
                WhitespaceOnlyRule(),
                CommentOnlyRule(),
                ImportAddRule(),
                AdditiveRule(),
                StructuralRule(),
                UnknownRule(),
            ]

        # Sort rules by priority (lower priority number runs first)
        self.rules = sorted(rules, key=lambda r: r.priority)

    def classify_block(self, block: ConflictBlock) -> ClassifiedConflict:
        """
        Classifies a single conflict block by running it through all registered rules.
        """
        for rule in self.rules:
            try:
                if rule.match(block):
                    logger.debug(f"Block {block.index} matched rule: {rule.name}")
                    resolution = rule.resolve(block)
                    return ClassifiedConflict(
                        block=block,
                        conflict_class=rule.conflict_class,
                        confidence=1.0
                        if resolution
                        else (
                            0.0
                            if rule.conflict_class
                            in (ConflictClass.STRUCTURAL, ConflictClass.UNKNOWN)
                            else 0.5
                        ),
                        resolution=resolution,
                        reason=rule.get_reason(block),
                    )
            except Exception as e:
                logger.error(
                    f"Error running rule {rule.name} on block {block.index}: {e}",
                    exc_info=True,
                )
                continue

        # Ultimate fallback (should be caught by UnknownRule though)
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
