# Omarchy Startup Apps Manager

A small Omarchy-native terminal UI for selecting desktop apps and their workspaces at login. It discovers graphical apps from `.desktop` entries, uses a theme-aware terminal main menu and `gum` for workspace prompts, and includes a rocket button for the Omarchy bar.

![Illustrative terminal preview with demo app names and workspaces](preview.png)

## Install

```sh
git clone https://github.com/KoffForAll/omarchy-startup-apps.git
cd omarchy-startup-apps
./install.sh
```

The installer requires `gum`, `omarchy` and a running Omarchy shell. It installs the script, launcher and `koffforall.startup-apps` bar widget and preserves an existing supported login hook. It does not change OmaControl or the existing selection.

## Use

Click the rocket in the bar or run `omarchy-startup-apps`. The opening screen shows the assigned startup workspaces and free workspaces 1–10. Type in the focused search field to narrow the list by app name, keywords, desktop ID, or acronym, in the style of the Omarchy launcher. Enter toggles the highlighted match; X or Space also works when the list is focused. Click a row to toggle it. Search never deselects hidden apps. Backspace edits the search; Escape clears a nonempty search first. Tab moves between search, list and buttons, or click a button directly:
- **Save (F2):** save the current selection and stay in the main menu.
- **Save and exit (F3):** save and close immediately.
- **Workspaces (F4):** review and change individual workspace assignments; return to the main menu to save.

Existing apps keep their assigned workspaces. When saving a newly selected app, choose a workspace (1–10 or Other for a number up to 99), or No fixed workspace. Clearing an existing startup list requires confirmation. Escape with an empty search closes without saving pending changes. After Save, those changes remain saved even if you later press Escape. If your terminal does not support the interactive controls, use `omarchy-startup-apps --classic` for the Gum menus.

On login, the launcher registers workspace rules with Hyprland before opening any selected app. This includes Chrome/Chromium installed web apps using their native Wayland application ID instead of the legacy crx_ value. Rules are applied at login and last until Hyprland reloads its configuration. Assigning a workspace does not modify OmaControl or other window-rule configuration. Apps sharing one window class cannot have conflicting assignments; apps without a reliably matching class may need the No fixed workspace option. Avoid selecting an app for autostart in another manager at the same time.

The selection is saved in `~/.config/omarchy-startup-apps/selected-apps.txt` (one desktop ID per line, optionally followed by a tab and workspace number). Older ID-only files are supported. `omarchy-startup-apps --list` lists applications and IDs.

Optional: set `~/.config/omarchy-startup-apps/launch-delay` to an integer from 0 to 120 (seconds between launch requests) to reduce simultaneous startup load. Missing or invalid values keep the original immediate launch behavior. Workspace assignments are registered before any app starts.

## Remove

Remove the bar widget with `omarchy plugin remove koffforall.startup-apps`. Delete `~/.local/bin/omarchy-startup-apps` and its desktop launcher from `~/.local/share/applications/`. Remove this manager's startup hook from `~/.config/hypr/autostart.lua` (either the delayed `o.exec_on_start(...)` line or the original `o.launch_on_start(...)` line containing `omarchy-startup-apps --launch`). Keep or remove its selection directory as desired.

## License

MIT — see [LICENSE](LICENSE).

### Language
Right-click the rocket to choose System / Auto, English, Suomi or Deutsch. From a terminal: omarchy-startup-apps --language en (or auto/fi/de). This never changes the saved apps or workspace assignments.
