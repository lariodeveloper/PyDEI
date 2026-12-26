# Trust Mode Implementation Plan

**Goal:** open an unknown project without running any of its code.

**Spec:** `docs/desenvolvimento/specs/2026-12-26-trust-mode-design.md`

## Review Focus

- Preferences that cannot be saved: Trust still applies to this session.
- Cancelling the question for a recent project keeps it in the list.
- Stop trusting while the app runs, or while the environment is being prepared.
- F5 and Ctrl+F5 in restricted mode.
- The Studio started from inside the untrusted folder.

### Task 1: `projects.py` — `set_trust(studio, root, trusted)`, `ask_trust(page, studio, project) -> bool`; `create` trusts what it creates; start screen and terminal ask

### Task 2: `main_window.py` — nothing runs while `studio.trusted` is false; bar, Trust this project, Stop Trusting This Project

### Task 3: `__main__.py` — leave the current folder; `client.py` loses the `build/windows` warning; `open_in_new_studio` with `-P`

### Task 4: guide, real Studio with a hostile project, documents
