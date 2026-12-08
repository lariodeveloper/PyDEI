"""`pydei-studio [project_dir]`: open the Studio on a project folder."""

import sys
from pathlib import Path

import flet as ft

from .window import studio_main


def main() -> None:
    path = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()

    async def app(page: ft.Page) -> None:
        await studio_main(page, path)

    ft.run(app)


if __name__ == "__main__":
    main()
