<p align="center">
  <img src="logo.png" alt="PZ Backup Manager" width="270">
</p>

<h1 align="center">PZ Backup Manager</h1>

<p align="center">
  <strong>Protect your saves. Continue your survival.</strong><br>
  An independent save backup utility for Project Zomboid Sandbox worlds<br>
  Windows • Steam Deck / SteamOS • Linux
</p>

<p align="center">
  <a href="https://github.com/daxbe/PZ-Backup-Manager/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/daxbe/PZ-Backup-Manager?label=release"></a>
  <a href="https://github.com/daxbe/PZ-Backup-Manager/actions/workflows/tests.yml"><img alt="Tests" src="https://github.com/daxbe/PZ-Backup-Manager/actions/workflows/tests.yml/badge.svg?branch=main"></a>
  <a href="https://github.com/daxbe/PZ-Backup-Manager/actions/workflows/windows-build.yml"><img alt="Windows build" src="https://github.com/daxbe/PZ-Backup-Manager/actions/workflows/windows-build.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-green"></a>
  <a href="https://github.com/daxbe/PZ-Backup-Manager/releases"><img alt="Release downloads" src="https://img.shields.io/github/downloads/daxbe/PZ-Backup-Manager/total"></a>
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.it.md">Italiano</a>
</p>

<p align="center">
  <a href="https://github.com/daxbe/PZ-Backup-Manager/releases/latest"><img alt="Download latest release" src="https://img.shields.io/badge/DOWNLOAD-LATEST_RELEASE-b52d29?style=for-the-badge"></a>
</p>

PZ Backup Manager creates independent copies of local Sandbox saves and restores them to their original save name. It runs locally in the default browser; no cloud service, login or third-party Python packages are needed.

## Download

| Platform | Package | Requirements |
|---|---|---|
| Windows x64 | [Windows release](https://github.com/daxbe/PZ-Backup-Manager/releases/latest) — distribution ZIP or standalone EXE | Browser; Python included |
| Steam Deck / SteamOS | [Latest release](https://github.com/daxbe/PZ-Backup-Manager/releases/latest) — Source code (zip) | Python 3.10+ and browser |
| Linux | [Latest release](https://github.com/daxbe/PZ-Backup-Manager/releases/latest) — Source code (zip) | Python 3.10+ and browser |

> [!IMPORTANT]
> Before creating or restoring backups, exit the current game session and return to the Project Zomboid main menu, or close the game. Do not enter a game session until the operation finishes.

## Screenshots

### Main interface

Create, manage and restore your Project Zomboid
save backups from a simple interface.

![Main interface](screenshots/dashboard.png)

### Customizable settings

Choose your language, save location and backup directory.

![Application settings](screenshots/settings.png)

### Safety backups

Automatically preserve your current save before restoring
a previous backup.

![Safety backups](screenshots/safety-backups.png)

---

## Features

- Italian and English interface, with persistent language preference.
- Configurable Sandbox save location and backup location (including a removable drive).
- Create, restore, rename and delete manual backups.
- Automatic safety backup before replacing an existing save.
- Separate collapsible safety-backup list with selective and bulk deletion after confirmation.
- Fixed-height save and backup lists, progress and free-space information.
- Compatible with metadata and backups created by PZ Backup Manager 1.x.
- Localhost-only browser interface with an instance-specific access token.

## Requirements

- For the source version only: Python 3.10 or later (recommended: 3.10–3.13), available from [python.org](https://www.python.org/downloads/) or your Linux distribution.
- A default web browser.
- Sufficient free disk space for full backup and restore copies.
- Project Zomboid installed and local Sandbox saves. The game can be closed or at its main menu.

**Windows users:** download the standalone Windows x64 executable or ZIP from the [Releases page](https://github.com/daxbe/PZ-Backup-Manager/releases/latest). It embeds Python and does not require a separate Python installation. The source version still requires Python.

## Quick start

Download a ZIP release or clone the repository. Extract the entire folder.

### Windows

**Standalone release (recommended):** download and double-click `PZBackupManager.exe`. No Python installation is needed. A default browser is still required. Use only a build from your trusted release; the EXE is unsigned.

**Running from source:**

1. Install Python 3 if it is not already available.
2. Double-click `start_windows.bat`, or open a terminal in this folder and run:

   ```powershell
   py -3 manager.py
   ```

   If the Python Launcher is not available, use `python manager.py`.

### SteamOS / Linux

Open a terminal in the extracted folder:

```bash
bash start_linux.sh
```

Optional per-user desktop/menu installation (no sudo):

```bash
bash install.sh
```

Before upgrading an older installed version, select **Close manager** in its interface. Closing only the browser tab does not stop the program. The installer refuses to overwrite a running manager.

## Build the Windows standalone EXE

**GitHub Actions (no local Windows build environment needed):**

1. Push the complete source folder (including `.github`) to your repository.
2. Open **Actions → Build Windows standalone executable → Run workflow**.
3. When the workflow passes, download **PZBackupManager-Windows-x64** from its artifacts. This contains the actual executable, SHA-256 checksum and release ZIP.
4. To publish automatically as a release, push tag `v2.1.0`. The workflow runs on a Windows runner, tests the resulting EXE and attaches the artifacts to the tag's GitHub Release only if the tests pass.

**Build locally on a Windows x64 development PC** with Python 3.12 x64 installed: double-click `build_windows.bat`. The script creates an isolated build environment and uses PyInstaller. The resulting `dist/PZBackupManager.exe` bundles the Python runtime, interface and icon. The release ZIP includes license notices and a SHA-256 checksum. The user of the EXE does not need Python.

## Settings

Select **Settings** in the top toolbar. Choose **English** or **Italiano**, enter the absolute paths for saves and backups, and click **Save**. Settings are applied immediately, if no operation is running, and remembered across sessions.

| System | Default Sandbox saves | Default backups |
|---|---|---|
| Windows | `%USERPROFILE%\Zomboid\Saves\Sandbox` | `%USERPROFILE%\Zomboid\Backup` |
| Steam Deck | `/home/deck/Zomboid/Saves/Sandbox` | `/home/deck/Zomboid/Backup` |
| Linux | `~/Zomboid/Saves/Sandbox` | `~/Zomboid/Backup` |

For nonstandard installations or Proton prefixes, enter the actual Sandbox directory. The backup directory is created if necessary; the application rejects overlapping or nested save and backup folders. Changing the backup path does **not** move existing copies. Select the previous path to see its backups again.

Settings file: `%LOCALAPPDATA%\PZBackupManager\settings.json` on Windows, `~/.config/pz-backup-manager/settings.json` (or `$XDG_CONFIG_HOME/pz-backup-manager/settings.json`) on Linux. If a custom drive becomes inaccessible and startup fails, reconnect it or, with the manager stopped, rename `settings.json` to `settings.json.old` to restore defaults. This does not remove any actual backups.

## Use

1. Exit the current game session and stay at the main menu (or close the game). The manager deliberately does not check game processes.
2. Select a save and click **Create backup**. Every copy is independent.
3. Select a manual or safety backup and click **Restore**. Confirm the restore, and wait for completion. An existing save is copied to a new safety backup before replacement.
4. **Rename** changes only the display name of a manual backup. Its physical folder and original save name remain unchanged.
5. The **Safety backups** panel is collapsed by default. Expand it to restore/delete individual backups or delete all safety backups. Bulk deletion never targets manual backups or original saves.
6. Click **Close manager** to stop the local service.

Do not enter a game session until an operation finishes. Keep an additional off-device copy of valuable saves. A backup may not be usable across different game versions or incompatible filesystem names.

## Backup structure and compatibility

```text
Backup/
  <unique-backup-id>/
    backup.json
    save/
      ... complete save files ...
```

The version 1 metadata schema and original save name are preserved. Do not edit the metadata or move individual files out of a backup. Hidden temporary or rollback directories can remain after an unexpected interruption; inspect their contents before removing them.

## Development and testing

Run `python test_manager.py` (or `python3 test_manager.py` on Linux). All tests create isolated temporary saves and backups. The included GitHub Actions workflow runs the Python regression suite on Windows and Ubuntu, with Python 3.10 and 3.12.

Release v2.1.0 was built and published using GitHub Actions, including a successful automated smoke test of the actual executable on a Windows runner. Manual verification on a Windows PC is still pending.

## Support and contributions

- [Report an issue or suggest a feature](https://github.com/daxbe/PZ-Backup-Manager/issues).
- Include your application version, operating system, game version and steps to reproduce the issue. Do not publish personal information or private save files.
- Contributions via pull requests are welcome.
- See the [changelog](CHANGELOG.md) and [release history](https://github.com/daxbe/PZ-Backup-Manager/releases).

## License and affiliation

This is an independent, unofficial utility and is not associated with or endorsed by The Indie Stone or Valve. Project Zomboid and Steam/Steam Deck names identify the supported products. The supplied survival-themed artwork is used only for the application icon and browser favicon; the UI heading remains text.

Released under the [MIT License](LICENSE), Copyright (c) 2026 Daniele Besi. See [third-party notices](THIRD_PARTY_NOTICES.md) for bundled components and artwork.
