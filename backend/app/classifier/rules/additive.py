import ast
import textwrap
from typing import Optional, List, Set, Dict
from app.models.schemas import ConflictBlock, ConflictClass
from app.classifier.rules.base import Rule


class AdditiveRule(Rule):
    """
    Matches if one or both sides ONLY added new top-level entities
    (functions, classes, variables, statements) that do not overlap.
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

    def _get_top_level_entities(self, code: str) -> Dict[str, ast.AST]:
        """
        Returns a dictionary mapping top-level entity descriptions to their AST nodes.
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
                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            entities[f"var:{target.id}"] = node
                else:
                    # Statement-based entities
                    entities[f"stmt:{i}:{type(node).__name__}"] = node
            return entities
        except:
            return {}

    def match(self, block: ConflictBlock) -> bool:
        """
        Matches if there are no structural conflicts between additions.
        """
        ours_entities = self._get_top_level_entities(block.ours_raw)
        theirs_entities = self._get_top_level_entities(block.theirs_raw)

        if not ours_entities and not theirs_entities:
            return False

        if not block.ours_raw.strip() or not block.theirs_raw.strip():
            return True

        ours_names = set(ours_entities.keys())
        theirs_names = set(theirs_entities.keys())
        common_keys = ours_names.intersection(theirs_names)

        from app.parser.ast_parser import compare_ast_structure

        for key in common_keys:
            if not compare_ast_structure(ours_entities[key], theirs_entities[key]):
                return False

        return True

    def resolve(self, block: ConflictBlock) -> Optional[str]:
        ours_entities = self._get_top_level_entities(block.ours_raw)
        theirs_entities = self._get_top_level_entities(block.theirs_raw)

        all_keys = sorted(list(set(ours_entities.keys()) | set(theirs_entities.keys())))

        resolved_nodes = []
        for key in all_keys:
            if key in ours_entities:
                resolved_nodes.append(ast.unparse(ours_entities[key]))
            else:
                resolved_nodes.append(ast.unparse(theirs_entities[key]))

        return "\n\n".join(resolved_nodes)

    def get_reason(self, block: ConflictBlock) -> str:
        return "Both sides added independent new code entities. Merged both."
