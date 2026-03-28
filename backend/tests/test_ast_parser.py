import pytest
import ast
from app.parser.ast_parser import (
    parse_with_stdlib,
    compare_ast_structure,
    parse_with_tree_sitter,
    full_parse,
)


def test_parse_valid_code():

    code = "def foo():\n    return 1"
    info = parse_with_stdlib(code)
    assert info.is_valid
    assert "FunctionDef" in info.top_level_node_types
    assert "foo" in info.top_level_node_names


def test_parse_invalid_code():
    code = "def foo("  # Syntax error
    info = parse_with_stdlib(code)
    assert not info.is_valid
    assert info.tree is None
    # In Python 3.12 error message changed
    assert "never closed" in info.error or "SyntaxError" in info.error


def test_compare_ast_identical():
    code1 = "def foo():\n    return 1"
    code2 = "def  foo ( ) :\n    return 1"  # Different spacing
    tree1 = ast.parse(code1)
    tree2 = ast.parse(code2)
    assert compare_ast_structure(tree1, tree2)


def test_compare_ast_different():
    code1 = "def foo():\n    return 1"
    code2 = "def foo():\n    return 2"
    tree1 = ast.parse(code1)
    tree2 = ast.parse(code2)
    assert not compare_ast_structure(tree1, tree2)


def test_top_level_imports():
    code = "import os\nfrom math import sqrt"
    info = parse_with_stdlib(code)
    assert info.is_valid


def test_tree_sitter_fallback():
    # Code with syntax error that tree-sitter might handle better
    code = "def foo(x, ):\n    pass"  # Trailing comma in params is now valid in some py versions but let's try something clearly broken
    code = "def foo(x\n    pass"  # Missing closing paren

    info_std = parse_with_stdlib(code)
    assert not info_std.is_valid

    info_ts = parse_with_tree_sitter(code)
    # Tree-sitter might still report error but it should have a tree
    assert info_ts.ts_tree is not None
    # Depending on how broken, top_level_node_types might have 'function_definition'
    # but the node might have children with errors.


def test_full_parse_logic():
    code = "def foo(): return 1"
    info = full_parse(code)
    assert info.is_valid
    assert info.tree is not None  # Used stdlib

    code_broken = "def foo("
    info = full_parse(code_broken)
    # Even if broken, full_parse returns the tree-sitter result
    assert info.ts_tree is not None
    assert info.tree is None
