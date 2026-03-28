import pytest
from typing import Optional
from app.models.schemas import ConflictBlock, ClassifiedConflict, ConflictClass
from app.classifier.rules.base import Rule
from app.classifier.classifier import Classifier


# Simple dummy rule for testing the orchestrator
class DummyRule(Rule):
    def __init__(self, name="Dummy", priority=10, match_result=True):
        self._name = name
        self._priority = priority
        self._match_result = match_result

    @property
    def name(self) -> str:
        return self._name

    @property
    def priority(self) -> int:
        return self._priority

    @property
    def conflict_class(self) -> ConflictClass:
        return ConflictClass.IDENTICAL

    def match(self, block: ConflictBlock) -> bool:
        return self._match_result

    def resolve(self, block: ConflictBlock) -> Optional[str]:
        return "resolved" if self._match_result else None


def test_classifier_rule_priority():
    # Rule 1 has higher priority (lower number)
    rule1 = DummyRule(name="HighPriority", priority=1, match_result=True)
    rule2 = DummyRule(name="LowPriority", priority=10, match_result=True)

    classifier = Classifier(rules=[rule2, rule1])

    block = ConflictBlock(
        index=0,
        start_line=1,
        end_line=5,
        ours_raw="ours",
        theirs_raw="theirs",
        ours_ast_valid=True,
        theirs_ast_valid=True,
    )

    result = classifier.classify_block(block)
    assert result.reason == "Matched rule: HighPriority"
    assert result.conflict_class == ConflictClass.IDENTICAL


def test_classifier_fallback():
    # Rule never matches
    rule = DummyRule(match_result=False)
    classifier = Classifier(rules=[rule])

    block = ConflictBlock(
        index=0,
        start_line=1,
        end_line=5,
        ours_raw="ours",
        theirs_raw="theirs",
        ours_ast_valid=True,
        theirs_ast_valid=True,
    )

    result = classifier.classify_block(block)
    assert result.conflict_class == ConflictClass.UNKNOWN
    assert "No classification rules matched" in result.reason


def test_classifier_empty_rules():
    classifier = Classifier(rules=[])
    block = ConflictBlock(
        index=0, start_line=1, end_line=5, ours_raw="ours", theirs_raw="theirs"
    )
    result = classifier.classify_block(block)
    assert result.conflict_class == ConflictClass.UNKNOWN
