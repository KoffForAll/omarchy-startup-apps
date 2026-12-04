# Omarchy Startup Apps Manager

A small Omarchy-native terminal UI for choosing which installed desktop apps launch at login.
It discovers graphical applications from `.desktop` entries, uses `gum choose` (so colors come from the active terminal/Omarchy theme), saves selected app IDs, and launches those apps at login through Omarchy's `autostart.lua` helper.

## Install

```bash
unzip omarchy-startup-apps.zip
cd omarchy-startup-apps
chmod +x install.sh
./install.sh
```

If `gum` is missing:

```bash
sudo pacman -S gum
./install.sh
```

## Use

```bash
omarchy-startup-apps
```

Choose one or more apps in the list, then confirm. Press Escape to cancel without changing the saved list. The saved selections are in `~/.config/omarchy-startup-apps/selected-apps.txt`.

To see detected applications and their desktop IDs:

```bash
omarchy-startup-apps --list
```

## Notes

- App discovery reads user and system `.desktop` files, excludes hidden and `NoDisplay` entries, and refreshes the list every time the manager opens.
- The interface inherits the active terminal palette, so it follows theme color changes without a separate theme configuration.
- It does not modify Omarchy's files under `/usr/share/omarchy`; it adds one line to `~/.config/hypr/autostart.lua`.
- `gtk-launch` is preferred for launching apps because it respects desktop-entry behavior. If it is unavailable, the script uses a basic `Exec` fallback.
- To disable automatic launch, remove the `o.launch_on_start("omarchy-startup-apps --launch")` line from `~/.config/hypr/autostart.lua`. Your selected list remains saved.
