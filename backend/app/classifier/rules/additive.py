import ast
from typing import Optional, List, Set, Dict
from app.models.schemas import ConflictBlock, ConflictClass
from app.classifier.rules.base import Rule


class AdditiveRule(Rule):
    """
    Matches if one or both sides ONLY added new top-level definitions
    (functions, classes, variables) that do not overlap.
    In a conflict, we check if one side is a structural subset of the other,
    or if both sides added independent new nodes.

    Simplified version:
    1. Extract all top-level definition names from both sides.
    2. Check if the intersection of names is empty OR if the overlapping
       definitions are identical.
    """

    @property
    def name(self) -> str:
        return "ADDITIVE"

    @property
    def priority(self) -> int:
        return 5

    @property
    def conflict_class(self) -> ConflictClass:
        return ConflictClass.ADDITIVE

    def _get_top_level_defs(self, code: str) -> Dict[str, ast.AST]:
        """
        Returns a dictionary mapping top-level names to their AST nodes.
        """
        try:
            tree = ast.parse(code)
            defs = {}
            for node in tree.body:
                if isinstance(
                    node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
                ):
                    defs[node.name] = node
                elif isinstance(node, ast.Assign):
                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            defs[target.id] = node
                # We ignore other types for this rule to be safe
            return defs
        except:
            return {}

    def match(self, block: ConflictBlock) -> bool:
        """
        Matches if both sides are valid ASTs and we can safely merge additions.
        """
        if not block.ours_ast_valid or not block.theirs_ast_valid:
            return False

        ours_defs = self._get_top_level_defs(block.ours_raw)
        theirs_defs = self._get_top_level_defs(block.theirs_raw)

        if not ours_defs and not theirs_defs:
            return False

        # If one side is empty (but valid AST), it's additive
        if not block.ours_raw.strip() or not block.theirs_raw.strip():
            return True

        # Check for name collisions
        ours_names = set(ours_defs.keys())
        theirs_names = set(theirs_defs.keys())
        common_names = ours_names.intersection(theirs_names)

        # If there are common names, they must have identical code
        # (This handles cases where one side added a function and the other didn't touch it,
        # but the conflict block includes some common context).
        from app.parser.ast_parser import compare_ast_structure

        for name in common_names:
            if not compare_ast_structure(ours_defs[name], theirs_defs[name]):
                return False

        return True

    def resolve(self, block: ConflictBlock) -> Optional[str]:
        """
        Merges definitions from both sides.
        """
        ours_defs = self._get_top_level_defs(block.ours_raw)
        theirs_defs = self._get_top_level_defs(block.theirs_raw)

        all_names = sorted(list(set(ours_defs.keys()) | set(theirs_defs.keys())))

        resolved_nodes = []
        for name in all_names:
            if name in ours_defs:
                resolved_nodes.append(ast.unparse(ours_defs[name]))
            else:
                resolved_nodes.append(ast.unparse(theirs_defs[name]))

        return "\n\n".join(resolved_nodes)

    def get_reason(self, block: ConflictBlock) -> str:
        return "Both sides added independent new definitions. Merged both."
