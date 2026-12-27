# TapoControl

Windows app to discover and control Tapo P110 plugs on your LAN (on/off, live power draw). Control is local, no cloud calls.

## Install
Run `dist\TapoControl-Setup.exe` (build it first, see below). It installs per user, no admin needed, and can start the app with Windows.

## First run
The app opens on Devices and never asks for a login by itself. Press `Connect plugs` and enter the email and password of your Tapo app. The email and known plugs go in `%APPDATA%\TapoControl\tapo.db`. The password goes in Windows Credential Manager. Change them under Settings, `Plug login`. When the plugs refuse the login, the app stops asking them and Devices shows why, because a plug locks itself after repeated failed logins.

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
Version 0.3.0: installer 165 MB, installed 615 MB. Memory without a login: 50 MB in the tray after a start with Windows, 137 MB with the window open, 89 MB one minute after closing it.
