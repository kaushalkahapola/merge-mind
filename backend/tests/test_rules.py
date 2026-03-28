import pytest
from app.models.schemas import ConflictBlock, ConflictClass
from app.classifier.rules.identical import IdenticalRule
from app.classifier.rules.whitespace import WhitespaceOnlyRule
from app.classifier.rules.comment_only import CommentOnlyRule
from app.classifier.rules.import_add import ImportAddRule
from app.classifier.rules.additive import AdditiveRule
from app.classifier.rules.structural import StructuralRule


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


def test_import_add_rule_matches():
    rule = ImportAddRule()
    block = ConflictBlock(
        index=0,
        start_line=1,
        end_line=5,
        ours_raw="import os\nimport sys",
        theirs_raw="import sys\nimport math",
        ours_ast_valid=True,
        theirs_ast_valid=True,
    )
    assert rule.match(block)


def test_import_add_rule_no_match():
    rule = ImportAddRule()
    block = ConflictBlock(
        index=0,
        start_line=1,
        end_line=5,
        ours_raw="import os",
        theirs_raw="x = 1",
        ours_ast_valid=True,
        theirs_ast_valid=True,
    )
    assert not rule.match(block)


def test_additive_rule_matches():
    rule = AdditiveRule()
    block = ConflictBlock(
        index=0,
        start_line=1,
        end_line=5,
        ours_raw="def foo():\n    return 1",
        theirs_raw="def bar():\n    return 2",
        ours_ast_valid=True,
        theirs_ast_valid=True,
    )
    assert rule.match(block)
    resolution = rule.resolve(block)
    assert "def foo():" in resolution
    assert "def bar():" in resolution


def test_additive_rule_no_match():
    rule = AdditiveRule()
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


def test_structural_rule_matches():
    rule = StructuralRule()
    block = ConflictBlock(
        index=0,
        start_line=1,
        end_line=5,
        ours_raw="def foo():\n    return 1",
        theirs_raw="def foo():\n    return 2",
        ours_ast_valid=True,
        theirs_ast_valid=True,
    )
    assert rule.match(block)
    assert rule.resolve(block) is None
    assert "`foo`" in rule.get_reason(block)


def test_structural_rule_no_match():
    rule = StructuralRule()
    block = ConflictBlock(
        index=0,
        start_line=1,
        end_line=5,
        ours_raw="def foo():\n    return 1",
        theirs_raw="def bar():\n    return 1",  # Different names
        ours_ast_valid=True,
        theirs_ast_valid=True,
    )
    assert not rule.match(block)
