import pytest
from app.models.schemas import ConflictBlock, ConflictClass
from app.classifier.rules.identical import IdenticalRule
from app.classifier.rules.whitespace import WhitespaceOnlyRule
from app.classifier.rules.comment_only import CommentOnlyRule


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
        theirs_raw="x = 1 \n\n y = 2 ",
        ours_ast_valid=True,
        theirs_ast_valid=True,
    )
    assert rule.match(block)


def test_whitespace_rule_no_match():
    rule = WhitespaceOnlyRule()
    block = ConflictBlock(
        index=0,
        start_line=1,
        end_line=5,
        ours_raw="x = 1",
        theirs_raw="x = 2",
        ours_ast_valid=True,
        theirs_ast_valid=True,
    )
    assert not rule.match(block)


def test_comment_only_rule_matches():
    rule = CommentOnlyRule()
    # Case with docstring added
    block = ConflictBlock(
        index=0,
        start_line=1,
        end_line=5,
        ours_raw='def foo():\n    """My docstring"""\n    return 1',
        theirs_raw="def foo():\n    return 1",
        ours_ast_valid=True,
        theirs_ast_valid=True,
    )
    assert rule.match(block)
    # Case with comments
    block_comments = ConflictBlock(
        index=1,
        start_line=1,
        end_line=5,
        ours_raw="x = 1 # some comment",
        theirs_raw="x = 1",
        ours_ast_valid=True,
        theirs_ast_valid=True,
    )
    assert rule.match(block_comments)


def test_comment_only_rule_no_match():
    rule = CommentOnlyRule()
    block = ConflictBlock(
        index=0,
        start_line=1,
        end_line=5,
        ours_raw="def foo():\n    return 1",
        theirs_raw="def foo():\n    return 2",
        ours_ast_valid=True,
        theirs_ast_valid=True,
    )
    assert not rule.match(block)
