# Studio Visual Identity Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The Studio gets direction C ("Python blue and gold"): its own dark and light theme in both windows and in the code editor, its own side-bar icons, and the "two corners and a component" logo.

**Architecture:**
- A new `pydei.studio.theme` holds two token sets and maps them onto a Flet `ColorScheme`. Every Studio module colours its controls only through `ft.Colors.<ColorScheme role>`, so switching Dark/Light/System restyles everything with no rebuild.
- SVG icons and logos live in `pydei/studio/assets/`. A dev script draws the raster `.ico` and `.png`.
- Monaco gets `pydei-dark` and `pydei-light` themes in `index.html`.
- The design surface is wrapped in a container with Flet's default theme, so the form looks as it will run.

**Tech Stack:** Flet 1.1.4 (`ft.Theme`, `ColorScheme`, `ft.Image` SVG with `color`, `SharedPreferences`), Monaco 0.58 `defineTheme`, Pillow (dev-only), pytest.

**Spec:** `docs/desenvolvimento/specs/2026-12-13-visual-identity-design.md`

## Global Constraints

- **Token values** are exactly the spec's table:
  - Dark: canvas `#17202b`, chrome `#121a23`, editor `#1b2531`, border `#22303e`, text `#dbe3ec`, muted `#7f8fa1`, selection `#26405a`, accent `#f2b84b`, on_accent `#1b2531`, status `#2f6fb0`, blue `#3f86cf`.
  - Light: canvas `#f5f7fa`, chrome `#e9eef4`, editor `#ffffff`, border `#dde3ea`, text `#1b2531`, muted `#6b7a8c`, selection `#d6e4f3`, accent `#e0a12e`, on_accent `#1b2531`, status `#2f6fb0`, blue `#2f6fb0`.
  - Added by this plan: `error` Dark `#f28b82`, Light `#c4362c`.
- **Contrast:**
  - Text ≥ 4.5:1 against every background it sits on. Muted ≥ 3:1.
  - In the light theme, gold is never a text colour; it is only used for fills and bars.
- **Fonts:** UI in `Segoe UI`; code and console in `Cascadia Code, Consolas`. No font is bundled.
- **The design surface keeps the runtime's default look.** The Studio theme never reaches the user's form.
- **No colour literal outside `theme.py`:** no hex value and no fixed palette colour (`BLUE_400`, `GREEN`, …). Only `ft.Colors.<role>` of `ColorScheme`, plus `TRANSPARENT` and `with_opacity` of a role.
- **Text and dependencies:**
  - UI strings live only in `strings.py`, in English.
  - Pillow is a dev dependency only (HPND, permissive). There is no new runtime dependency.
- **Commits and tests:**
  - Commits carry no `Co-Authored-By` or other Claude attribution. Never `--no-verify`.
  - Run tests with `env -u VIRTUAL_ENV uv run pytest ...`, and mkdocs with `uv run --group docs mkdocs build --strict`.

## Review Focus

1. **Switching theme at runtime:**
   - With a file open, the editor, the tabs, the Explorer selection and the status bar all change.
   - The designer window follows too.
   - Nothing keeps the old colour.

   Checked visually in Task 4 (screenshots after switching both ways). Pinned in code by the "no literal colours" scan (Task 3).
2. **The form in the designer:** it keeps the runtime look in both Studio themes. A Label in the form does not turn slate-blue in Dark. Checked by a screenshot in Task 4.
3. **Unreadable text:** muted text on the editor or chrome background, or the "Run" label on gold. Pinned by `test_contrast` over every pair (Task 1).
4. **Missing or broken icon file** (for example a package installed without the assets): the Studio must still start. Pinned by `test_assets_are_packaged` (Task 2), which checks that the assets ship in the wheel configuration.
5. **Saved theme choice that is unreadable or unknown** (an old value): the Studio falls back to System. Pinned by `test_mode_from_saved` (Task 1).

---

### Task 1: Theme tokens and Flet theme (`pydei.studio.theme`)

**Files:**
- Create: `packages/pydei-studio/src/pydei/studio/theme.py`, `packages/pydei-studio/tests/test_theme.py`
- Modify: `packages/pydei-studio/src/pydei/studio/editor_area.py` (move `_is_dark` to `theme.is_dark`)

**Interfaces:**
- Produces:
  - `Tokens`: frozen dataclass with str fields `canvas, chrome, editor, border, text, muted, selection, accent, on_accent, status, blue, error`. `DARK: Tokens` and `LIGHT: Tokens` hold the Global Constraints values.
  - `contrast(fg: str, bg: str) -> float`: the WCAG 2.x ratio of two `#rrggbb` colours.
  - `build_theme(t: Tokens) -> ft.Theme`:
    - `font_family="Segoe UI"` and `visual_density=ft.VisualDensity.COMPACT`;
    - `color_scheme` with the role map below;
    - component themes that keep controls flat and small: buttons with a 4 px radius and no elevation; tabs with a `secondary` indicator; `divider_color` = border; tooltip, scrollbar and dialog on the token colours.
  - `MODES = {"dark": ft.ThemeMode.DARK, "light": ft.ThemeMode.LIGHT, "system": ft.ThemeMode.SYSTEM}`.
  - `mode_from_saved(value: object) -> ft.ThemeMode`: `MODES.get(value, SYSTEM)` for strings, `SYSTEM` otherwise.
  - `apply_theme(page: ft.Page, mode: ft.ThemeMode) -> None`: sets `page.theme = build_theme(LIGHT)`, `page.dark_theme = build_theme(DARK)` and `page.theme_mode = mode`. It does not call `update()`.
  - `is_dark(page) -> bool`: the same logic as today's `editor_area._is_dark`.
  - `CODE_FONT = "Cascadia Code, Consolas"`.

  **Role map** (`ColorScheme` field ← token):

  | Role | Token |
  |---|---|
  | `surface` | canvas |
  | `on_surface` | text |
  | `on_surface_variant` | muted |
  | `surface_container_low` | chrome |
  | `surface_container_lowest` | editor |
  | `outline_variant` | border |
  | `outline` | muted |
  | `primary` | blue |
  | `on_primary` | `#ffffff` |
  | `secondary` | accent |
  | `on_secondary` | on_accent |
  | `secondary_container` | selection |
  | `on_secondary_container` | text |
  | `tertiary` | status |
  | `on_tertiary` | `#ffffff` |
  | `error` | error |

- [ ] **Step 1: Failing tests** (`test_theme.py`)

```python
PAIRS = [("text", "canvas"), ("text", "editor"), ("text", "chrome"), ("text", "selection"),
         ("on_accent", "accent"), ("error", "canvas"), ("error", "editor")]

@pytest.mark.parametrize("tokens", [DARK, LIGHT], ids=["dark", "light"])
def test_contrast(tokens):
    for fg, bg in PAIRS:
        assert contrast(getattr(tokens, fg), getattr(tokens, bg)) >= 4.5, (fg, bg)
    for bg in ("canvas", "editor", "chrome"):
        assert contrast(tokens.muted, getattr(tokens, bg)) >= 3, ("muted", bg)
    assert contrast("#ffffff", tokens.status) >= 4.5

def test_contrast_known_values():
    assert contrast("#000000", "#ffffff") == pytest.approx(21)
    assert contrast("#777777", "#777777") == pytest.approx(1)

def test_build_theme_maps_tokens():
    theme = build_theme(DARK)
    assert theme.color_scheme.surface == DARK.canvas
    assert theme.color_scheme.secondary == DARK.accent
    assert theme.color_scheme.surface_container_lowest == DARK.editor
    assert theme.font_family == "Segoe UI"

def test_mode_from_saved():
    assert mode_from_saved("dark") == ft.ThemeMode.DARK
    assert mode_from_saved("light") == ft.ThemeMode.LIGHT
    for bad in (None, "", "neon", 3):
        assert mode_from_saved(bad) == ft.ThemeMode.SYSTEM

def test_apply_theme_sets_both():
    page = SimpleNamespace(theme=None, dark_theme=None, theme_mode=None)
    apply_theme(page, ft.ThemeMode.DARK)
    assert page.theme.color_scheme.surface == LIGHT.canvas
    assert page.dark_theme.color_scheme.surface == DARK.canvas
    assert page.theme_mode == ft.ThemeMode.DARK
```

- [ ] **Step 2: Run to verify they fail**

  Run: `env -u VIRTUAL_ENV uv run pytest packages/pydei-studio/tests/test_theme.py -q`

  Expected: FAIL with an ImportError.

- [ ] **Step 3: Implement `theme.py`**, and point `editor_area` at `theme.is_dark`.
  - If a token fails a contrast pair, adjust that token minimally and record a ruling.
  - Keep the hue.
  - Update the spec's table in the same commit.

- [ ] **Step 4: Run the studio tests.** Expected: all pass.

- [ ] **Step 5: Commit**: `git commit -m "feat(studio): theme tokens and Flet theme"`

---

### Task 2: Icons, logo and client icon

**Files:**
- Create in `packages/pydei-studio/src/pydei/studio/assets/`:
  - `icons/explorer.svg`, `icons/search.svg`, `icons/designer.svg`;
  - `logo-dark.svg`, `logo-light.svg`;
  - `logo.ico`, `logo.png`.
- Create:
  - `scripts/build_logo.py`;
  - `packages/pydei-studio/tests/test_assets.py`.
- Modify:
  - `pyproject.toml`: add `pillow` to the `dev` group;
  - the pydei-studio `pyproject.toml`, if needed, so the assets ship in the wheel;
  - `scripts/build_client.py`: copy `logo.png` as the client app icon.

**Interfaces:**
- Produces:
  - `pydei.studio.assets.ASSETS: Path`, the assets folder;
  - `icon_path(name: str) -> Path`, which returns `ASSETS / "icons" / f"{name}.svg"`;
  - `logo_path(dark: bool) -> Path`;
  - `LOGO_ICO: Path`.
  - Put these in `pydei/studio/assets/__init__.py`, or in `theme.py`. Either works, as long as the names match.

**What to draw:**
- **Icons:** 24×24 `viewBox`, `fill="none"`, `stroke="#ffffff"`, `stroke-width="1.6"`, round caps and joins. White, so `ft.Image(color=...)` can tint them. The paths come from the approved mockup:
  - **explorer:** a folder `M3 7.5a1.5 1.5 0 0 1 1.5-1.5h4l2 2h9a1.5 1.5 0 0 1 1.5 1.5v8A1.5 1.5 0 0 1 19.5 19h-15A1.5 1.5 0 0 1 3 17.5z` plus a line `M7 13h6`;
  - **search:** a circle (cx 10.5, cy 10.5, r 6), a handle `M15 15l5 5` and a line `M8 10.5h5`;
  - **designer:** a window `rect 3,4 18×16 rx2`, a title line `M3 8h18`, a control `rect 6.5,11 6×3 rx1` and a line `M6.5 17h11`.
- **Logo** (48×48 `viewBox`):
  - blue corner `M6 26V12a6 6 0 0 1 6-6h14v8H14v12z`;
  - gold corner `M42 22v14a6 6 0 0 1-6 6H22v-8h12V22z`;
  - a centre square at `x19 y19`, 10×10, `rx2`.
  - `logo-dark.svg`: blue `#3f86cf`, gold `#f2b84b`, centre `#dbe3ec`.
  - `logo-light.svg`: blue `#2f6fb0`, gold `#e0a12e`, centre `#1b2531`.
- **App icon** (`build_logo.py` with Pillow): the dark logo on a `#17202b` rounded tile with a radius of 22% of the size. Draw it at 4× and downsample for antialiasing.
  - `logo.png` is 256 px.
  - `logo.ico` holds 16, 32, 48 and 256 px.
  - The script is run once and its outputs are committed. It is not run in the tests.

- [ ] **Step 1: Failing tests** (`test_assets.py`)

```python
@pytest.mark.parametrize("name", ["explorer", "search", "designer"])
def test_icon_is_tintable_svg(name):
    root = ET.parse(icon_path(name)).getroot()
    assert root.tag.endswith("svg") and root.get("viewBox") == "0 0 24 24"
    assert root.get("stroke") == "#ffffff"

@pytest.mark.parametrize("dark", [True, False])
def test_logo_svg(dark):
    assert ET.parse(logo_path(dark)).getroot().get("viewBox") == "0 0 48 48"

def test_ico_has_sizes():
    data = LOGO_ICO.read_bytes()
    count = int.from_bytes(data[4:6], "little")
    sizes = {data[6 + 16 * i] or 256 for i in range(count)}
    assert sizes >= {16, 32, 48, 256}

def test_assets_are_packaged():  # Review Focus 4
    # the wheel config must include non-.py files under pydei/studio/assets
    ...
```

  `test_assets_are_packaged` reads the pydei-studio build config.
  - With hatchling, check that `assets` is not excluded.
  - Simplest robust check: build the wheel to `tmp_path` with `uv build --wheel packages/pydei-studio -o tmp_path` and assert that `pydei/studio/assets/icons/explorer.svg` and `pydei/studio/assets/logo.ico` are in the zip.
  - Mark it slow-tolerant; no network is needed.

- [ ] **Step 2: Run to verify they fail**

  Run: `env -u VIRTUAL_ENV uv run pytest packages/pydei-studio/tests/test_assets.py -q`

  Expected: FAIL with an ImportError or a missing file.

- [ ] **Step 3: Create the SVGs and `assets/__init__.py`.**
  - `uv add --dev pillow`.
  - Write and run `uv run python scripts/build_logo.py`.
  - Make `build_client.py` copy `logo.png` to the client app's icon location for `flet build windows`. The location is `<client project>/assets/icon.png`, per the Flet build docs; check it in `flet build --help` or the docs.
  - Add the copied icon to the client fingerprint so a logo change triggers a rebuild.

- [ ] **Step 4: Run the tests.** Open `logo.png` with the Read tool and look at it; it should match the mockup. Expected: PASS.

- [ ] **Step 5: Commit**: `git commit -m "feat(studio): icons, logo and client icon"`

---

### Task 3: Restyle both windows and the editor

**Files:**
- Modify:
  - `main_window.py`, `designer_window.py`, `editor_area.py`, `explorer.py`, `search_panel.py`, `tree.py`, `design_area.py`, `bottom_panel.py`, `strings.py`;
  - `packages/pydei-editor/src/pydei/editor/web/index.html`.
- Test: `packages/pydei-studio/tests/test_theme.py` (add the scan).

**Interfaces:**
- Consumes: `apply_theme`, `mode_from_saved`, `MODES`, `is_dark`, `CODE_FONT` (Task 1); `icon_path`, `logo_path`, `LOGO_ICO` (Task 2).
- Produces:
  - `Studio.theme_mode: ft.ThemeMode`;
  - `async Studio.set_theme(mode: ft.ThemeMode) -> None`, which applies the mode to both pages, updates them, sets `editor.editor.dark` and saves `SharedPreferences` key `"pydei.theme"` with the `MODES` key.

**Strings:**
- `theme` "Theme", `theme_dark` "Dark", `theme_light` "Light", `theme_system` "System".
- Reuse the existing `running`.

- [ ] **Step 1: Failing test, the literal-colour scan**

```python
ROLES = {f.name.upper() for f in dataclasses.fields(ft.ColorScheme)} | {"TRANSPARENT"}
STUDIO = Path(theme.__file__).parent

def test_no_literal_colours_outside_theme():
    for path in STUDIO.glob("*.py"):
        if path.name == "theme.py":
            continue
        text = path.read_text(encoding="utf-8")
        assert not re.search(r'"#[0-9a-fA-F]{6}"', text), path.name
        for name in re.findall(r"ft\.Colors\.([A-Z0-9_]+)", text):
            assert name in ROLES, f"{path.name}: ft.Colors.{name}"
```

  Run it. Expected: FAIL, naming `design_area.py` (`BLUE_400`) and `main_window.py` (`GREEN`).

- [ ] **Step 2: Restyle.** Use only role colours:
  - **Both windows:**
    - `apply_theme(page, studio.theme_mode)`;
    - `page.window.icon = str(LOGO_ICO)`;
    - `page.bgcolor = ft.Colors.SURFACE`.
  - **Startup:** the main window reads `SharedPreferences` `"pydei.theme"` with `mode_from_saved` before it builds its layout. If the read raises, use SYSTEM and continue.
  - **Selections:**
    - The `BLUE_400` selections in Explorer, tree, search and tabs become `SECONDARY_CONTAINER`.
    - The selected component in the design area becomes `PRIMARY`; its drop slot uses `with_opacity(0.6, PRIMARY)`.
    - The running dot becomes `SECONDARY`.
  - **Menu bar:**
    - `SURFACE_CONTAINER_LOW` background;
    - the logo (`ft.Image(src=logo_path(is_dark))`, 16 px) plus the text "PyDEI" at its left;
    - View gains a `Theme` submenu with Dark, Light and System, each calling `studio.set_theme`.
  - **Activity bar:**
    - background `SURFACE_CONTAINER_LOW`, width 48;
    - one button per icon (Explorer, Search, Designer): `ft.Image(src=icon_path(...), width=24, color=ON_SURFACE if active else ON_SURFACE_VARIANT)`;
    - the active one gets a 2 px `SECONDARY` bar on its left edge;
    - tooltips from `strings`;
    - Designer calls `studio.show_designer()`.
  - **Toolbar:**
    - `Run` becomes a filled button on `SECONDARY` with `ON_SECONDARY` text, radius 4;
    - Stop and Restart become text buttons;
    - remove `running_status` from the toolbar.
  - **Status bar** (new, at the bottom of the main window):
    - a `Container` of height 22 on `TERTIARY`, with text in `ON_TERTIARY`, size 12;
    - it shows the project name, plus the running dot and "Running" when the app runs;
    - `refresh_run_controls` updates it.
  - **Editor area:**
    - tab bar on `SURFACE`;
    - the active tab on `SURFACE_CONTAINER_LOWEST`, with a 2 px `SECONDARY` top border;
    - the editor background follows Monaco.
  - **Designer window:**
    - panels without the 1 px box: a header text in `ON_SURFACE_VARIANT` and `OUTLINE_VARIANT` dividers;
    - the design surface is wrapped in `ft.Container(theme=ft.Theme(), theme_mode=ft.ThemeMode.SYSTEM, ...)`, so the form keeps the runtime look.
  - **Console:** `font_family=CODE_FONT`.
  - **Monaco** (`index.html`):
    - `monaco.editor.defineTheme('pydei-dark', {base: 'vs-dark', inherit: true, rules: [...], colors: {...}})` and `pydei-light`, using the token hexes;
    - keywords `accent` in dark and `#9a6400` in light. That light value is the one non-token colour, needed for legible gold-family text: contrast ≥ 4.5 on white. Rule it in the ledger.
    - `configure()` uses `pydei-dark` or `pydei-light`, and sets the body background to the editor token;
    - `fontFamily: "'Cascadia Code', Consolas, monospace"`.
  - **About:** shows the logo (48 px) above the text, using the existing dialog helper or an `AlertDialog`.

- [ ] **Step 3: Run the scan and the whole suite**

  Run: `env -u VIRTUAL_ENV uv run pytest -q && uv run ruff check . && uv run ruff format --check .`

  Expected: all pass.

- [ ] **Step 4: Commit**: `git commit -m "feat(studio): Python blue and gold theme in both windows and the editor"`

---

### Task 4: Visual check and close

**Files:**
- Modify:
  - `docs/pendencias.md`;
  - `docs/desenvolvimento/especificacao-tecnica-do-prototipo.md` §13 (item 27);
  - `docs/desenvolvimento/requisitos-do-projeto.md` §23.1 (one sentence);
  - `TAREFAS02.md` (8.1 becomes "Concluída").

- [ ] **Step 1: Screenshots.**
  - Run the Studio on a copy of `examples/hello`.
  - Capture both windows in Dark and in Light, switching the theme from the View menu while running, with `main_window.py` open. Use a scratch script: PowerShell `System.Drawing` screen capture, or Flet `page.window` plus `Ctrl+Shift+S` if available.
  - Read each PNG and check:
    - no control keeps old Material colours;
    - text is readable;
    - the form in the designer keeps its runtime look;
    - the icons are tinted;
    - the logo appears in the title bar, the menu and About.
  - Fix what is off.
  - If a screenshot cannot be produced, record it as not verified.

- [ ] **Step 2: Theme persistence.** Close and reopen the Studio: the theme chosen before is used. If `SharedPreferences` does not persist in the compiled client, record that in `pendencias.md` and leave it per session.

- [ ] **Step 3: Docs.**
  - Tech spec item 27: tokens, role mapping, the scan rule, the design surface keeping the runtime look, assets and the logo script.
  - Pendências: high contrast; file-type icons; palette icons; the `.exe` icon not verified until a client rebuild.
  - Run `graphify update .`.

- [ ] **Step 4: Full verification**

  Run: `env -u VIRTUAL_ENV uv run pytest -q && uv run ruff check . && uv run --group docs mkdocs build --strict`

  Expected: green.

- [ ] **Step 5: Commit**: `git commit -m "docs: close task 8.1 (Studio visual identity)"`
