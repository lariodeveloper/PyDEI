"""Insert event methods into user code, leaving every other byte unchanged (spec 6.3)."""

from pathlib import Path

import parso
from parso.utils import split_lines

_BOM = b"\xef\xbb\xbf"


class CodeEditError(Exception):
    pass


def _is_body_comment(line: str, class_column: int) -> bool:
    stripped = line.lstrip(" \t")
    return stripped.startswith("#") and len(line) - len(stripped) > class_column


def ensure_method(path: Path, class_name: str, method_name: str, is_async: bool) -> bool:
    """Add `def method_name(self, event)` to the class. False if the method already exists."""
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        raise CodeEditError(f"File not found: {path}") from None
    bom = _BOM if raw.startswith(_BOM) else b""
    try:
        text = raw[len(bom) :].decode("utf-8")
    except UnicodeDecodeError as exc:
        raise CodeEditError(f"{path.name} is not UTF-8: {exc}") from None
    newline = "\r\n" if "\r\n" in text else "\n"

    module = parso.parse(text)
    classdef = next((c for c in module.iter_classdefs() if c.name.value == class_name), None)
    if classdef is None:
        raise CodeEditError(f"Class {class_name} not found in {path.name}")
    if any(f.name.value == method_name for f in classdef.iter_funcdefs()):
        return False
    suite = classdef.children[-1]
    if suite.type != "suite":
        raise CodeEditError(f"Class {class_name} in {path.name} has its body on one line")

    lines = split_lines(text, keepends=True)
    first = next(c for c in suite.children if c.type != "newline")
    row, column = first.start_pos
    indent = lines[row - 1][:column]

    # Last line of the class: its last code line, plus indented comments that follow it.
    end_row, end_col = classdef.end_pos
    last = end_row if end_col else end_row - 1
    scan = last
    while scan < len(lines) and (
        not lines[scan].strip() or _is_body_comment(lines[scan], classdef.start_pos[1])
    ):
        scan += 1
        if lines[scan - 1].strip():
            last = scan

    head = "".join(lines[:last])
    if not head.endswith(("\n", "\r")):
        head += newline
    method = (
        f"{newline}{indent}{'async ' if is_async else ''}def {method_name}(self, event):{newline}"
        f"{indent}{indent}pass{newline}"
    )
    result = head + method + "".join(lines[last:])
    path.write_bytes(bom + result.encode("utf-8"))
    return True
