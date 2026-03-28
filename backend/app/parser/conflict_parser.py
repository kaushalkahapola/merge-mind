from typing import List, Optional
from app.models.schemas import ConflictBlock

# Git conflict markers
OURS_MARKER = "<<<<<<<"
BASE_MARKER = "|||||||"
THEIRS_MARKER = ">>>>>>>"
DIVIDER_MARKER = "======="


def parse_conflicts(content: str) -> List[ConflictBlock]:
    """
    Parses string content line-by-line to extract Git conflict blocks.

    Returns a list of ConflictBlock objects with 1-indexed line numbers.
    The raw strings for ours, theirs, and optional base blocks are captured.
    """
    lines = content.splitlines()
    conflicts: List[ConflictBlock] = []

    current_conflict_index = 0
    in_ours = False
    in_base = False
    in_theirs = False

    # Using dictionaries to temporarily store block data before creating Pydantic models
    temp_block = None

    for i, line in enumerate(lines):
        line_num = i + 1

        if line.startswith(OURS_MARKER):
            # Start of a new conflict block
            temp_block = {
                "index": current_conflict_index,
                "start_line": line_num,
                "ours_lines": [],
                "base_lines": None,
                "theirs_lines": [],
            }
            in_ours = True
            in_base = False
            in_theirs = False
            current_conflict_index += 1

        elif line.startswith(BASE_MARKER) and in_ours:
            # Transition from ours to base (3-way merge)
            in_ours = False
            in_base = True
            temp_block["base_lines"] = []

        elif line.startswith(DIVIDER_MARKER) and (in_ours or in_base):
            # Transition to theirs block
            in_ours = False
            in_base = False
            in_theirs = True

        elif line.startswith(THEIRS_MARKER) and in_theirs:
            # End of conflict block
            in_theirs = False

            # Construct final ConflictBlock and add to list
            conflict_block = ConflictBlock(
                index=temp_block["index"],
                start_line=temp_block["start_line"],
                end_line=line_num,
                ours_raw="\n".join(temp_block["ours_lines"]),
                theirs_raw="\n".join(temp_block["theirs_lines"]),
                base_raw="\n".join(temp_block["base_lines"])
                if temp_block["base_lines"] is not None
                else None,
                ours_ast_valid=False,
                theirs_ast_valid=False,
            )
            conflicts.append(conflict_block)
            temp_block = None

        elif temp_block:
            # We are inside a conflict block, collect lines for the active section
            if in_ours:
                temp_block["ours_lines"].append(line)
            elif in_base:
                temp_block["base_lines"].append(line)
            elif in_theirs:
                temp_block["theirs_lines"].append(line)

    return conflicts
