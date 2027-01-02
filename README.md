# Omarchy Startup Apps Manager

A small Omarchy-native terminal UI for selecting desktop apps and their workspaces at login. It discovers graphical apps from `.desktop` entries, uses `gum` (colors follow the active terminal theme), and includes a rocket button for the Omarchy bar.

![Illustrative terminal preview with demo app names and workspaces](preview.png)

## Install

```sh
git clone https://github.com/KoffForAll/omarchy-startup-apps.git
cd omarchy-startup-apps
./install.sh
```

The installer requires `gum`, `omarchy` and a running Omarchy shell. It installs the script, launcher and `koffforall.startup-apps` bar widget and preserves an existing supported login hook. It does not change OmaControl or the existing selection.

## Use

Click the rocket in the bar or run `omarchy-startup-apps`. The opening screen shows your saved startup apps by workspace and which of workspaces 1–10 have no assigned startup apps. Saved app rows show a workspace number only if you assigned one. Select or deselect apps with X or Space (the key is shown below the list), then press Enter. If nothing is selected, the manager asks whether to select again, explicitly clear all startup apps, or cancel. Choose a workspace (1–10 or Other for a number up to 99) for each newly selected app, or No fixed workspace to leave its placement to the window manager. Existing apps keep their saved workspaces automatically. A final list shows all selected apps ordered by workspace; select any app to change its workspace, then choose Save and exit. Escape cancels the entire selection. Nothing changes until you save.

On login, the launcher registers workspace rules with Hyprland before opening any selected app. This includes Chrome/Chromium installed web apps using their native Wayland application ID instead of the legacy crx_ value. Rules are applied at login and last until Hyprland reloads its configuration. Assigning a workspace does not modify OmaControl or other window-rule configuration. Apps sharing one window class cannot have conflicting assignments; apps without a reliably matching class may need the No fixed workspace option. Avoid selecting an app for autostart in another manager at the same time.

The selection is saved in `~/.config/omarchy-startup-apps/selected-apps.txt` (one desktop ID per line, optionally followed by a tab and workspace number). Older ID-only files are supported. `omarchy-startup-apps --list` lists applications and IDs.

Optional: set `~/.config/omarchy-startup-apps/launch-delay` to an integer from 0 to 120 (seconds between launch requests) to reduce simultaneous startup load. Missing or invalid values keep the original immediate launch behavior. Workspace assignments are registered before any app starts.

## Remove

Remove the bar widget with `omarchy plugin remove koffforall.startup-apps`. Delete `~/.local/bin/omarchy-startup-apps` and its desktop launcher from `~/.local/share/applications/`. Remove this manager's startup hook from `~/.config/hypr/autostart.lua` (either the delayed `o.exec_on_start(...)` line or the original `o.launch_on_start(...)` line containing `omarchy-startup-apps --launch`). Keep or remove its selection directory as desired.

## License

MIT — see [LICENSE](LICENSE).

### Language
Right-click the rocket to choose System / Auto, English, Suomi or Deutsch. From a terminal: omarchy-startup-apps --language en (or auto/fi/de). This never changes the saved apps or workspace assignments.
