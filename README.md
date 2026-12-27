# TapoControl

Windows app to discover and control Tapo P110 plugs on your LAN (on/off, live power draw). Control is local, no cloud calls.

## Install
Run `dist\TapoControl-Setup.exe` (build it first, see below). It installs per user, no admin needed, and can start the app with Windows.

## First run
The app opens on Devices and never asks for a login by itself. Press `Connect plugs` and enter the email and password of your Tapo app. The email and known plugs go in `%APPDATA%\TapoControl\tapo.db`. The password goes in Windows Credential Manager. Change them under Settings, `Plug login`. When the plugs refuse the login, the app stops asking them and Devices shows why, because a plug locks itself after repeated failed logins.

## AI agents (MCP)
The MCP page lets AI agents on this computer use the app. It is off at first. There is a switch for everything, one per category and one per tool; a tool works only when all three are on. After the first switch only the reading tools are on.

Press `Copy for Claude Code` and run the copied command, or `Copy for Codex` and add the lines to `config.toml`. The copied text holds a secret key: whoever has it can use the tools that are on. `New key` ends the access of every agent. The app must run (the tray is enough). Address: `http://127.0.0.1:26513/mcp`.

## Develop
```
winget install astral-sh.uv
winget install pnpm.pnpm
uv sync
cd frontend && pnpm install && pnpm build && cd ..
uv run run.py
uv run pytest
```
The pages are a Vue app in `frontend/`, shown in a QtWebEngine window without a web server. To work on them:
- `pnpm dev` in `frontend/` opens them in a browser with sample data. `?demo=signed-out`, `empty` or `offline` shows other states.
- `uv run run.py --dev` shows the running dev server in the app, with the real plugs.

Errors go in `%APPDATA%\TapoControl\app.log`.

## Build the installer
```
packaging/build.bat
```
Builds the pages, the app and the installer. Needs pnpm, and [Inno Setup](https://jrsoftware.org/isinfo.php) (`winget install JRSoftware.InnoSetup`) for the final `Setup.exe`. Without it the build stops at `dist\TapoControl\`.

## Size and memory
Version 0.4.0: installer 172 MB, installed 628 MB. Memory of 0.3.0 without a login: 50 MB in the tray after a start with Windows, 137 MB with the window open, 89 MB one minute after closing it.
