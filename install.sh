#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="$HOME/.local/bin"
APP_DIR="$HOME/.local/share/applications"
AUTOSTART="$HOME/.config/hypr/autostart.lua"
mkdir -p "$BIN_DIR" "$APP_DIR" "$(dirname "$AUTOSTART")"
install -m 755 "$SCRIPT_DIR/omarchy-startup-apps" "$BIN_DIR/omarchy-startup-apps"

if ! command -v gum >/dev/null 2>&1; then
  echo "Missing dependency: gum"
  echo "On Omarchy, install it with: sudo pacman -S gum"
  echo "Then run this installer again."
  exit 1
fi

# Add a single Omarchy-native login hook, without replacing the user's config.
if ! grep -Fq 'o.launch_on_start("omarchy-startup-apps --launch")' "$AUTOSTART" 2>/dev/null; then
  cat >> "$AUTOSTART" <<'LUA'

-- Omarchy Startup Apps Manager: launch apps selected by the user.
o.launch_on_start("omarchy-startup-apps --launch")
LUA
fi

cat > "$APP_DIR/omarchy-startup-apps.desktop" <<'DESKTOP'
[Desktop Entry]
Type=Application
Name=Startup Apps Manager
Comment=Choose which installed apps launch when you log in
Exec=foot -e omarchy-startup-apps
Terminal=false
Categories=Settings;Utility;
DESKTOP

# Menu extension is optional and is not edited automatically to avoid touching user data.
echo "Installed Startup Apps Manager."
echo "Run: omarchy-startup-apps"
echo "It uses gum and your terminal's active Omarchy theme, so theme colors follow automatically."
echo "Login launching is enabled in: $AUTOSTART"
echo "Log out and back in (or reboot) to test automatic launching."
