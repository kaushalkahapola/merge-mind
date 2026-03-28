import ast
import textwrap
from typing import Optional, List, Set, Dict
from app.models.schemas import ConflictBlock, ConflictClass
from app.classifier.rules.base import Rule
from app.parser.ast_parser import compare_ast_structure


class StructuralRule(Rule):
    """
    Matches if both sides are valid ASTs but they modified the SAME
    top-level definition or statement in different ways.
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

    def _get_top_level_entities(self, code: str) -> Dict[str, ast.AST]:
        """
        Returns a dictionary mapping top-level entity descriptions to their AST nodes.
        Entities are functions, classes, or a string representation of other statements.
        """
        try:
            tree = ast.parse(textwrap.dedent(code))
            entities = {}
            for i, node in enumerate(tree.body):
                if isinstance(
                    node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
                ):
                    entities[f"def:{node.name}"] = node
                elif isinstance(node, ast.Assign):
                    # Handle top level assignments
                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            entities[f"var:{target.id}"] = node
                else:
                    # For other statements, we use their index or type as a proxy
                    # if they are within a conflict block.
                    entities[f"stmt:{i}:{type(node).__name__}"] = node
            return entities
        except:
            return {}

    def match(self, block: ConflictBlock) -> bool:
        """
        Matches if there's an overlap in entity keys and the code is structurally different.
        """
        ours_entities = self._get_top_level_entities(block.ours_raw)
        theirs_entities = self._get_top_level_entities(block.theirs_raw)

        common_keys = set(ours_entities.keys()).intersection(
            set(theirs_entities.keys())
        )

        for key in common_keys:
            if not compare_ast_structure(ours_entities[key], theirs_entities[key]):
                self._last_matched_key = key
                return True

        # Also check if they both have ONLY one statement each and it's different
        if len(ours_entities) == 1 and len(theirs_entities) == 1:
            key_ours = list(ours_entities.keys())[0]
            key_theirs = list(theirs_entities.keys())[0]
            if not compare_ast_structure(
                ours_entities[key_ours], theirs_entities[key_theirs]
            ):
                self._last_matched_key = "statement"
                return True

        return False

    def resolve(self, block: ConflictBlock) -> Optional[str]:
        return None

    def get_reason(self, block: ConflictBlock) -> str:
        key = getattr(self, "_last_matched_key", "a definition")
        clean_name = key.split(":")[-1] if ":" in key else key
        return f"Both sides modified the same entity `{clean_name}` in different ways. Needs structural review."
