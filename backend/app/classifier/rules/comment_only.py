import ast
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
        return 3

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
        Note: ast.parse() doesn't include comments, so they are ignored by default.
        Docstrings ARE included in AST, so we strip them manually.
        """
        if not block.ours_ast_valid or not block.theirs_ast_valid:
            return False

        try:
            tree_ours = ast.parse(block.ours_raw)
            tree_theirs = ast.parse(block.theirs_raw)

            self._strip_docstrings(tree_ours)
            self._strip_docstrings(tree_theirs)

            return compare_ast_structure(tree_ours, tree_theirs)
        except:
            return False

    def resolve(self, block: ConflictBlock) -> Optional[str]:
        """
        In a real implementation, we would merge the comments/docstrings.
        For now, we prefer the one with more content (likely the one with the new docstring).
        """
        if len(block.ours_raw) >= len(block.theirs_raw):
            return block.ours_raw
        return block.theirs_raw

    def get_reason(self, block: ConflictBlock) -> str:
        return "Changes are related to comments or docstrings only."
