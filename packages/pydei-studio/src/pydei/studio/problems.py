"""Diagnostics of the open documents, as the language server publishes them
(spec 2026-12-13-diagnostics). No Flet here."""

from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import url2pathname

from .strings import TEXT

ERROR = 1  # LSP DiagnosticSeverity; 2 warning, 3 information, 4 hint


@dataclass(frozen=True)
class Problem:
    path: Path
    line: int  # 0-based, as in LSP
    column: int  # 0-based, UTF-16
    end_line: int
    end_column: int
    severity: int
    message: str


def uri_path(uri: str) -> Path:
    parts = urlparse(uri)
    server = f"//{parts.netloc}" if parts.netloc else ""  # \\\\server\\folder
    return Path(url2pathname(server + parts.path))


def _problem(path: Path, diagnostic: dict) -> Problem:
    start, end = diagnostic["range"]["start"], diagnostic["range"]["end"]
    return Problem(
        path,
        start["line"],
        start["character"],
        end["line"],
        end["character"],
        diagnostic.get("severity", ERROR),  # LSP: no severity means error
        diagnostic["message"],
    )


class Problems:
    def __init__(self) -> None:
        self._by_uri: dict[str, list[Problem]] = {}

    def set(self, uri: str, diagnostics: list[dict]) -> bool:
        """Replace the problems of `uri`; True when that changed anything."""
        path = uri_path(uri)
        found = [_problem(path, d) for d in diagnostics]
        if found == self._by_uri.get(uri, []):
            return False
        if found:
            self._by_uri[uri] = found
        else:
            del self._by_uri[uri]
        return True

    def clear(self, uri: str | None = None) -> bool:
        """Forget `uri` (None: everything); True when there was something to forget."""
        if uri is None:
            had = bool(self._by_uri)
            self._by_uri.clear()
            return had
        return self._by_uri.pop(uri, None) is not None

    def of(self, uri: str) -> list[Problem]:
        return list(self._by_uri.get(uri, []))

    def counts(self, uri: str) -> tuple[int, int]:
        """(errors, everything else)."""
        found = self._by_uri.get(uri, [])
        errors = sum(1 for p in found if p.severity == ERROR)
        return errors, len(found) - errors

    def uris(self) -> list[str]:
        return list(self._by_uri)

    def all(self) -> list[Problem]:
        found = [p for problems in self._by_uri.values() for p in problems]
        return sorted(found, key=lambda p: (str(p.path), p.line, p.column))


def summary(errors: int, others: int) -> str:
    """ "2 errors, 1 warning"; "" when there is nothing."""
    parts = []
    if errors:
        parts.append(
            TEXT["problem_error"] if errors == 1 else TEXT["problem_errors"].format(n=errors)
        )
    if others:
        parts.append(
            TEXT["problem_warning"] if others == 1 else TEXT["problem_warnings"].format(n=others)
        )
    return ", ".join(parts)


def reveal_length(problem: Problem) -> int:
    """How much to select when going to a problem: its range on one line, else 1."""
    if problem.end_line == problem.line and problem.end_column > problem.column:
        return problem.end_column - problem.column
    return 1
