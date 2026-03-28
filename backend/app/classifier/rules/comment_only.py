import ast
import textwrap
from typing import Optional, List
from app.models.schemas import ConflictBlock, ConflictClass
from app.classifier.rules.base import Rule
from app.parser.ast_parser import compare_ast_structure


class CommentOnlyRule(Rule):
    """
    Matches if both sides are identical after removing all comments and docstrings.
    """

    @property
    def name(self) -> str:
        return "COMMENT_ONLY"

    @property
    def priority(self) -> int:
        return 2

    @property
    def conflict_class(self) -> ConflictClass:
        return ConflictClass.COMMENT_ONLY

    def _strip_docstrings(self, tree: ast.AST):
        """
        Recursively removes docstrings from the AST.
        """
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.Module)):
                if (
                    node.body
                    and isinstance(node.body[0], ast.Expr)
                    and isinstance(node.body[0].value, ast.Constant)
                    and isinstance(node.body[0].value.value, str)
                ):
                    # Remove the docstring expression
                    node.body.pop(0)

    def match(self, block: ConflictBlock) -> bool:
        """
        Parses both sides, strips docstrings, and compares structure.
        """
        try:
            # We use dedent here to handle conflicts within indented blocks
            tree_ours = ast.parse(textwrap.dedent(block.ours_raw))
            tree_theirs = ast.parse(textwrap.dedent(block.theirs_raw))

            self._strip_docstrings(tree_ours)
            self._strip_docstrings(tree_theirs)

            return compare_ast_structure(tree_ours, tree_theirs)
        except:
            return False

    def resolve(self, block: ConflictBlock) -> Optional[str]:
        """
        Prefer the one with more content (likely new docstring).
        """
        if len(block.ours_raw) >= len(block.theirs_raw):
            return block.ours_raw
        return block.theirs_raw

    def get_reason(self, block: ConflictBlock) -> str:
        return "Changes are related to comments or docstrings only."
