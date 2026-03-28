import ast
from typing import Optional, List, Set, Dict
from app.models.schemas import ConflictBlock, ConflictClass
from app.classifier.rules.base import Rule
from app.parser.ast_parser import compare_ast_structure


class StructuralRule(Rule):
    """
    Matches if both sides are valid ASTs but they modified the SAME
    top-level definition in different ways.
    This rule doesn't resolve; it flags for AI.
    """

    @property
    def name(self) -> str:
        return "STRUCTURAL"

    @property
    def priority(self) -> int:
        return 6

    @property
    def conflict_class(self) -> ConflictClass:
        return ConflictClass.STRUCTURAL

    def _get_top_level_defs(self, code: str) -> Dict[str, ast.AST]:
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
            return defs
        except:
            return {}

    def match(self, block: ConflictBlock) -> bool:
        """
        Matches if there's an overlap in definition names and the code is different.
        """
        if not block.ours_ast_valid or not block.theirs_ast_valid:
            return False

        ours_defs = self._get_top_level_defs(block.ours_raw)
        theirs_defs = self._get_top_level_defs(block.theirs_raw)

        common_names = set(ours_defs.keys()).intersection(set(theirs_defs.keys()))

        for name in common_names:
            if not compare_ast_structure(ours_defs[name], theirs_defs[name]):
                # Both sides modified the same name differently
                self._last_matched_name = name
                return True

        return False

    def resolve(self, block: ConflictBlock) -> Optional[str]:
        return None  # Must be resolved by AI or human

    def get_reason(self, block: ConflictBlock) -> str:
        name = getattr(self, "_last_matched_name", "a definition")
        return f"Both sides modified the same definition `{name}` in different ways. Needs structural review."
