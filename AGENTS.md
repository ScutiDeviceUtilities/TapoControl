# TapoControl

## Agent instructions
This file is the one instruction file for every coding agent. Codex reads it directly; `CLAUDE.md` only imports it (`@AGENTS.md`) for Claude Code. Edit this file, never `CLAUDE.md`.

## Project
- Every release has an installer and a portable ZIP, each with a `.sha256` file.
- A pushed version tag runs `.github/workflows/release.yml`, which builds and publishes them. Its steps mirror `packaging/build.ps1`: change both. The release text is `.github/release-notes.md` plus the changelog of GitHub. The version is in `pyproject.toml` and `packaging/installer.iss`. `packaging/installer_existing.iss` is shared by copy with AcerFanController and AsusFanController: change all three.
- Windows desktop app (PySide6) to discover and control Tapo P110 plugs over the LAN. Code in `src/` (`core/` logic, `web/` window and bridge, `app_api.py` methods for the pages, `tray.py`, `main.py` entry); pages in `frontend/` (Vue, from ConsoleTemplate); build files in `packaging/`.
- `src/web/` and the frontend's `ui/`, `shell/`, `lib/`, `charts/` hold nothing about Tapo: other apps copy them.
- A bridge method exists in `app_api.py`, `frontend/src/api/methods.json`, `api.ts` and `demo.ts`. Its arguments are checked against its type hints. It never returns or logs a password.
- `src/agents/` is the MCP server for AI agents (`server.py`), its switches (`tools.py`) and the page's methods (`api.py`). It holds nothing about Tapo. `agent_tools.py` lists what an agent may do here; tools call the checked methods of `app_api.py`.
- MCP listens on `127.0.0.1:26513` only while its overall switch is on, and only with the key from Credential Manager (`TapoControl MCP`). It starts switched off; then only the `read` category is on. Never add a tool for the login, the key or the switches, and never send the key to the page.
- The login dialog opens only when the user presses `Connect plugs` or `Plug login`. Never open it, or the window, at start or after a refused login.
- `controller.py` is the only module that talks to the plugs: `python-kasa` for credential-free LAN discovery (IPs only), `tapo` for control (the plugs use TPAP, which python-kasa 0.12 cannot drive). `core/plug_service.py` and `core/energy_service.py` call it through `AsyncRunner`, never directly on the Qt thread.
- `store.py`: SQLite at `%APPDATA%\TapoControl\tapo.db` holds the account email and known plugs. The password lives in Windows Credential Manager via `keyring`, never in the DB or a file.
- Credentials are typed into the app at runtime. No `.env`. Never read or print stored credentials.
- Dependencies: `pyproject.toml` + `uv.lock` (uv, not pip; no `requirements.txt`). Set up with `uv sync`; add packages with `uv add <pkg>` and commit the lock. If uv fails with os error 17 (cross-drive temp file), set `UV_CACHE_DIR` to a folder on the project's drive.
- Pages: pnpm, not npm. `pnpm build` in `frontend/` checks types and writes `frontend/dist`, which the app loads; `pnpm dev` shows them with sample data, `run.py --dev` shows port 26511 in the app.
- Lint: `.venv/Scripts/python.exe -m ruff check` (rules and line length in `pyproject.toml`); keep it clean.
- Tests: `.venv/Scripts/python.exe -m pytest`. Tests must not touch the network, real plugs, or the real keyring.
- Build: `packaging/build.bat` (needs pnpm) → `dist/TapoControl/`, plus `dist/TapoControl-Setup.exe` when Inno Setup is installed.
