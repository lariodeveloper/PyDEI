"""Editor tabs with a preview tab, as in VS Code (spec 2026-12-13-tabbed-editor). No Flet here."""

from dataclasses import dataclass, field
from pathlib import Path

from pydei.designer import Signature


@dataclass(eq=False)
class Tab:
    path: Path
    preview: bool = True
    dirty: bool = False
    read_only: bool = False
    bom: bool = False
    eol: str = "\n"
    signature: Signature | None = None
    deleted: bool = False
    unreadable: Signature | None = None  # disk state a reload failed on: don't retry it
    saved_breakpoints: list[int] = field(default_factory=list)  # their lines in the saved text


def _within(path: Path, root: Path) -> bool:
    return path == root or path.is_relative_to(root)


class TabSet:
    def __init__(self) -> None:
        self.tabs: list[Tab] = []
        self.active: Tab | None = None

    def find(self, path: Path) -> Tab | None:
        return next((t for t in self.tabs if t.path == path), None)

    def folder_of(self, tab: Tab) -> str:
        """The end of the tab's folder that tells it from the tabs of the same file name; empty
        when there are none."""
        same = [t.path for t in self.tabs if t is not tab and t.path.name == tab.path.name]
        folders = tab.path.parts[:-1]
        for count in range(1, len(folders) + 1 if same else 0):
            if all(p.parts[:-1][-count:] != folders[-count:] for p in same):
                return "/".join(folders[-count:])
        return ""

    def open(self, path: Path, preview: bool = True) -> tuple[Tab, Tab | None]:
        """Show `path`; returns the tab and the preview tab it replaced, if any."""
        tab = self.find(path)
        if tab is not None:
            if not preview:
                tab.preview = False
            self.active = tab
            return tab, None
        replaced = None
        tab = Tab(path, preview=preview)
        old = next((t for t in self.tabs if t.preview), None) if preview else None
        if old is not None:  # a preview tab never has changes: editing pins it
            self.tabs[self.tabs.index(old)] = tab
            replaced = old
        else:
            at = self.tabs.index(self.active) + 1 if self.active in self.tabs else len(self.tabs)
            self.tabs.insert(at, tab)
        self.active = tab
        return tab, replaced

    def pin(self, path: Path) -> None:
        self.find(path).preview = False

    def set_dirty(self, path: Path, dirty: bool) -> None:
        tab = self.find(path)
        tab.dirty = dirty
        if dirty:
            tab.preview = False

    def close(self, path: Path) -> Tab | None:
        """Remove the tab; returns the new active tab (right neighbour, else left)."""
        tab = self.find(path)
        index = self.tabs.index(tab)
        self.tabs.remove(tab)
        if self.active is tab:
            if self.tabs:
                self.active = self.tabs[min(index, len(self.tabs) - 1)]
            else:
                self.active = None
        return self.active

    def rename(self, old: Path, new: Path) -> list[tuple[Path, Path]]:
        """Follow a renamed file or folder; returns the (old, new) path of each moved tab."""
        moved = []
        for tab in self.tabs:
            if _within(tab.path, old):
                target = new / tab.path.relative_to(old)
                moved.append((tab.path, target))
                tab.path = target
        return moved

    def remove(self, paths: list[Path]) -> list[Tab]:
        """Close the tabs of deleted files and folders; returns them."""
        gone = [t for t in self.tabs if any(_within(t.path, p) for p in paths)]
        for tab in gone:
            self.close(tab.path)
        return gone

    def dirty_tabs(self) -> list[Tab]:
        return [t for t in self.tabs if t.dirty]
