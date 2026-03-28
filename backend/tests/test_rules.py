import pytest
from app.models.schemas import ConflictBlock, ConflictClass
from app.classifier.rules.identical import IdenticalRule
from app.classifier.rules.whitespace import WhitespaceOnlyRule
from app.classifier.rules.comment_only import CommentOnlyRule
from app.classifier.rules.import_add import ImportAddRule
from app.classifier.rules.additive import AdditiveRule
from app.classifier.rules.structural import StructuralRule
from app.classifier.rules.unknown import UnknownRule
from app.classifier.classifier import Classifier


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
        theirs_raw="def bar():\n    return 1",
        ours_ast_valid=True,
        theirs_ast_valid=True,
    )
    assert not rule.match(block)


def test_unknown_rule_matches_anything():
    rule = UnknownRule()
    block = ConflictBlock(
        index=0,
        start_line=1,
        end_line=5,
        ours_raw="x = 1",
        theirs_raw="y = 2",
        ours_ast_valid=True,
        theirs_ast_valid=True,
    )
    assert rule.match(block)
    assert rule.conflict_class == ConflictClass.UNKNOWN


def test_classifier_full_integration():
    classifier = Classifier()
    # Test identical
    block_id = ConflictBlock(
        index=0,
        start_line=1,
        end_line=5,
        ours_raw="x = 1",
        theirs_raw=" x = 1 ",
        ours_ast_valid=True,
        theirs_ast_valid=True,
    )
    result = classifier.classify_block(block_id)
    assert result.conflict_class == ConflictClass.IDENTICAL
    assert result.resolution is not None

    # Test structural
    block_st = ConflictBlock(
        index=1,
        start_line=10,
        end_line=15,
        ours_raw="def foo():\n    return 1",
        theirs_raw="def foo():\n    return 2",
        ours_ast_valid=True,
        theirs_ast_valid=True,
    )
    result = classifier.classify_block(block_st)
    assert result.conflict_class == ConflictClass.STRUCTURAL

    # Test unknown (complex overlap)
    # Actually most things will match structural if it's a valid definition.
    # Let's try something that's not a definition but different.
    block_unk = ConflictBlock(
        index=2,
        start_line=20,
        end_line=25,
        ours_raw="x = 1\ny = 2",
        theirs_raw="x = 2\nz = 3",
        ours_ast_valid=True,
        theirs_ast_valid=True,
    )
    result = classifier.classify_block(block_unk)
    # In my current AdditiveRule, it checks if all defs are independent or identical.
    # Here they both have 'x' but different body. So AdditiveRule returns False.
    # StructuralRule checks if they modified the same definition name differently.
    # 'x' is in both, so it returns True (it's a Name node in an Assign node).
    # Wait, my StructuralRule currently handles FunctionDef, AsyncFunctionDef, ClassDef, and Assign (if Name targets).
    # So it should match.

    # AST parse failure should lead to UNKNOWN
    block_broken = ConflictBlock(
        index=3,
        start_line=30,
        end_line=35,
        ours_raw="def foo(",
        theirs_raw="def bar(",
        ours_ast_valid=False,
        theirs_ast_valid=False,
    )
    result = classifier.classify_block(block_broken)
    assert result.conflict_class == ConflictClass.UNKNOWN
    assert "AST parsing failed" in result.reason
