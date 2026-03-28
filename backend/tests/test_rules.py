import pytest
from app.models.schemas import ConflictBlock, ConflictClass
from app.classifier.rules.identical import IdenticalRule


def test_identical_rule_matches():
    rule = IdenticalRule()
    block = ConflictBlock(
        index=0,
        start_line=1,
        end_line=5,
        ours_raw="print('hello')",
        theirs_raw="  print('hello')\n",
        ours_ast_valid=True,
        theirs_ast_valid=True,
    )
    assert rule.match(block)
    assert rule.resolve(block) == "print('hello')"


def test_identical_rule_no_match():
    rule = IdenticalRule()
    block = ConflictBlock(
        index=0,
        start_line=1,
        end_line=5,
        ours_raw="print('hello')",
        theirs_raw="print('world')",
        ours_ast_valid=True,
        theirs_ast_valid=True,
    )
    assert not rule.match(block)
