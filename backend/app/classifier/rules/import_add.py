import ast
import textwrap
from typing import Optional, List, Set
from app.models.schemas import ConflictBlock, ConflictClass
from app.classifier.rules.base import Rule


class ImportAddRule(Rule):
    """
    Matches if both sides ONLY added or modified import statements.
    Resolves by merging and deduplicating both sides.
    """

    @property
    def name(self) -> str:
        return "IMPORT_ADD"

    @property
    def priority(self) -> int:
        return 4

    @property
    def conflict_class(self) -> ConflictClass:
        return ConflictClass.IMPORT_ADD

    def _get_imports(self, code: str) -> Optional[Set[str]]:
        """
        Returns a set of normalized import strings if the code contains ONLY imports.
        Returns None if there are non-import statements.
        """
        try:
            tree = ast.parse(textwrap.dedent(code))
            import_strings = set()
            for node in tree.body:
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    # Get raw line for the import (simple approach)
                    # A better way would be to unparse the specific node
                    import_strings.add(ast.unparse(node))
                elif (
                    isinstance(node, ast.Expr)
                    and isinstance(node.value, ast.Constant)
                    and isinstance(node.value.value, str)
                ):
                    # Skip docstrings at top level if any
                    continue
                else:
                    # Found a non-import statement
                    return None
            return import_strings
        except:
            return None

    def match(self, block: ConflictBlock) -> bool:
        """
        Checks if both ours and theirs are exclusively import statements.
        """
        # Note: we check raw even if ours_ast_valid was false,
        # because dedent might make it valid.
        ours_imports = self._get_imports(block.ours_raw)
        theirs_imports = self._get_imports(block.theirs_raw)

        return ours_imports is not None and theirs_imports is not None

    def resolve(self, block: ConflictBlock) -> Optional[str]:
        """
        Merges, deduplicates, and sorts imports from both sides.
        """
        ours_imports = self._get_imports(block.ours_raw)
        theirs_imports = self._get_imports(block.theirs_raw)

        if ours_imports is None or theirs_imports is None:
            return None

        merged = sorted(list(ours_imports.union(theirs_imports)))
        return "\n".join(merged)

    def get_reason(self, block: ConflictBlock) -> str:
        return "Both sides added or modified import statements only. Merged and deduplicated."
