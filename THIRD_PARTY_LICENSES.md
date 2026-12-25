# Third-party licenses

PyDEI depends on the following projects. Their licenses apply to their code.

| Project | License | Used by |
|---|---|---|
| [Flet](https://github.com/flet-dev/flet) and flet-desktop | Apache-2.0 | pydei-runtime, pydei-studio |
| [Flutter](https://github.com/flutter/flutter) (bundled in the Flet desktop client) | BSD-3-Clause | pydei-runtime, pydei-studio |
| [Pydantic](https://github.com/pydantic/pydantic) and pydantic-core | MIT | pydei-core |
| [parso](https://github.com/davidhalter/parso) | MIT | pydei-designer |
| [debugpy](https://github.com/microsoft/debugpy) | MIT | pydei-studio |
| [pydevd](https://github.com/fabioz/PyDev.Debugger) (bundled in debugpy, unmodified) | EPL-1.0 | pydei-studio |

debugpy and pydevd are used only by the Studio. They are never part of the apps created with PyDEI.
