import pytest
from app.models.schemas import ConflictBlock, ConflictClass
from app.classifier.rules.identical import IdenticalRule
from app.classifier.rules.whitespace import WhitespaceOnlyRule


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


def test_whitespace_rule_matches():
    rule = WhitespaceOnlyRule()
    block = ConflictBlock(
        index=0,
        start_line=1,
        end_line=5,
        ours_raw="x = 1\ny = 2",
        theirs_raw="x = 1 \n\n y = 2 ",  # Extra blank lines and spaces
        ours_ast_valid=True,
        theirs_ast_valid=True,
    )
    assert rule.match(block)
    # Check that they match after normalization
    assert rule._normalize(block.ours_raw) == rule._normalize(block.theirs_raw)


def test_whitespace_rule_no_match():
    rule = WhitespaceOnlyRule()
    block = ConflictBlock(
        index=0,
        start_line=1,
        end_line=5,
        ours_raw="x = 1",
        theirs_raw="x = 2",  # Different logic
        ours_ast_valid=True,
        theirs_ast_valid=True,
    )
    assert not rule.match(block)
