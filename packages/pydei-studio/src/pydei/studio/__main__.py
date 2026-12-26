"""`pydei-studio [project_dir]`: open the Studio on a project folder, or on the start screen."""

import asyncio
import os
import sys
from pathlib import Path

from pydei.editor.client import workspace_root

from .client import configure_client
from .window import run_studio


def options(args: list[str]) -> tuple[Path | None, bool]:
    """(project folder, whether to start at the New Project screen: `--new`)."""
    if args and args[0] != "--new":
        return Path(args[0]).resolve(), False
    return None, bool(args)


def main() -> None:
    path, new_project = options(sys.argv[1:])
    warning = configure_client(os.environ, workspace_root(), Path.cwd())
    if warning:
        print(warning, file=sys.stderr)

    asyncio.run(run_studio(path, new_project))


if __name__ == "__main__":
    main()
