import ast
import textwrap
import logging
from typing import List, Optional, Set, Any
import tree_sitter_python as tspython
from tree_sitter import Language, Parser

logger = logging.getLogger(__name__)

# Initialize tree-sitter parser for Python
PY_LANGUAGE = Language(tspython.language())
ts_parser = Parser(PY_LANGUAGE)


class ASTInfo:
    """
    Stores structured information about a parsed AST.
    """

    def __init__(
        self,
        tree: Optional[ast.AST],
        is_valid: bool,
        error: Optional[str] = None,
        ts_tree: Any = None,
    ):
        self.tree = tree
        self.ts_tree = ts_tree
        self.is_valid = is_valid
        self.error = error
        self.top_level_node_types: List[str] = []
        self.top_level_node_names: List[str] = []

        if tree:
            self._extract_top_level_info()
        elif ts_tree:
            self._extract_ts_top_level_info()

    def _extract_top_level_info(self):
        """
        Extracts types and names of top-level nodes from standard library AST.
        """
        for node in ast.iter_child_nodes(self.tree):
            node_type = type(node).__name__
            self.top_level_node_types.append(node_type)

            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                self.top_level_node_names.append(node.name)
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    self.top_level_node_names.append(alias.name)
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                for alias in node.names:
                    self.top_level_node_names.append(f"{module}.{alias.name}")
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        self.top_level_node_names.append(target.id)

    def _extract_ts_top_level_info(self):
        """
        Extracts top-level info from tree-sitter tree.
        """
        root = self.ts_tree.root_node
        for child in root.children:
            self.top_level_node_types.append(child.type)
            if child.type == "function_definition":
                name_node = child.child_by_field_name("name")
                if name_node:
                    self.top_level_node_names.append(name_node.text.decode("utf8"))
            elif child.type == "class_definition":
                name_node = child.child_by_field_name("name")
                if name_node:
                    self.top_level_node_names.append(name_node.text.decode("utf8"))
            elif child.type in ("import_statement", "import_from_statement"):
                self.top_level_node_names.append(child.text.decode("utf8"))


def parse_with_stdlib(code: str) -> ASTInfo:
    """
    Attempts to parse Python code using the built-in ast module.
    Automatically dedents code to handle indented blocks.
    """
    try:
        dedented_code = textwrap.dedent(code)
        tree = ast.parse(dedented_code)
        return ASTInfo(tree, True)
    except SyntaxError as e:
        logger.debug(f"ast.parse failed: {e}")
        return ASTInfo(None, False, str(e))
    except Exception as e:
        logger.error(f"Unexpected error in ast.parse: {e}")
        return ASTInfo(None, False, str(e))


def parse_with_tree_sitter(code: str) -> ASTInfo:
    """
    Parses Python code using tree-sitter for robust fallback.
    """
    try:
        bytes_code = bytes(code, "utf8")
        tree = ts_parser.parse(bytes_code)
        is_valid = not tree.root_node.has_error
        return ASTInfo(None, is_valid, ts_tree=tree)
    except Exception as e:
        logger.error(f"tree-sitter parse failed: {e}")
        return ASTInfo(None, False, str(e))


def full_parse(code: str) -> ASTInfo:
    """
    Tries stdlib first, then tree-sitter fallback.
    """
    info = parse_with_stdlib(code)
    if not info.is_valid:
        return parse_with_tree_sitter(code)
    return info


def compare_ast_structure(tree1: Optional[ast.AST], tree2: Optional[ast.AST]) -> bool:
    """
    Structural comparison of two ASTs, ignoring line numbers/formatting.
    """
    if tree1 is None or tree2 is None:
        return tree1 == tree2
    if type(tree1) != type(tree2):
        return False

    for field, value1 in ast.iter_fields(tree1):
        if field in ("lineno", "col_offset", "end_lineno", "end_col_offset", "ctx"):
            continue
        value2 = getattr(tree2, field)
        if isinstance(value1, ast.AST):
            if not compare_ast_structure(value1, value2):
                return False
        elif isinstance(value1, list):
            if not isinstance(value2, list) or len(value1) != len(value2):
                return False
            for item1, item2 in zip(value1, value2):
                if isinstance(item1, ast.AST):
                    if not compare_ast_structure(item1, item2):
                        return False
                elif item1 != item2:
                    return False
        elif value1 != value2:
            return False
    return True
