#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="$HOME/.local/bin"
APP_DIR="$HOME/.local/share/applications"
AUTOSTART="$HOME/.config/hypr/autostart.lua"
PLUGIN_ID=koffforall.startup-apps
PLUGIN_DIR="$HOME/.config/omarchy/plugins/$PLUGIN_ID"
for dependency in gum omarchy omarchy-shell; do
  command -v "$dependency" >/dev/null || { echo "Missing dependency: $dependency" >&2; exit 1; }
done
omarchy plugin validate "$SCRIPT_DIR/plugin"
mkdir -p "$BIN_DIR" "$APP_DIR" "$(dirname "$AUTOSTART")"
install -m 755 "$SCRIPT_DIR/omarchy-startup-apps" "$BIN_DIR/omarchy-startup-apps"
# Preserve both the original and the delayed variants of the startup hook.
if ! grep -Eq '^[[:space:]]*o\.(exec_on_start|launch_on_start)\(.*omarchy-startup-apps --launch' "$AUTOSTART" 2>/dev/null; then
  cat >> "$AUTOSTART" <<'LUA'

-- Omarchy Startup Apps Manager: launch apps selected by the user after login.
o.exec_on_start("sleep 7 && omarchy-startup-apps --launch")
LUA
fi
cat > "$APP_DIR/omarchy-startup-apps.desktop" <<'DESKTOP'
[Desktop Entry]
Type=Application
Name=Startup Apps Manager
Comment=Choose which apps and workspaces launch when you log in
Exec=foot -e omarchy-startup-apps
Terminal=false
Categories=Settings;Utility;
DESKTOP
mkdir -p "$PLUGIN_DIR/i18n"
install -m 644 "$SCRIPT_DIR/plugin/manifest.json" "$SCRIPT_DIR/plugin/BarWidget.qml" "$SCRIPT_DIR/plugin/LanguageStrings.qml" "$SCRIPT_DIR/plugin/LanguagePreference.qml" "$PLUGIN_DIR/"
install -m 644 "$SCRIPT_DIR/plugin/i18n/"*.json "$PLUGIN_DIR/i18n/"
omarchy plugin validate "$PLUGIN_DIR"
omarchy-shell shell rescanPlugins >/dev/null
# `bar put` adds it when absent and preserves the user's existing placement.
for attempt in {1..20}; do
  if omarchy plugin list --json | jq -e --arg id "$PLUGIN_ID" 'any(.[]; .id == $id)' >/dev/null; then break; fi
  sleep 0.1
done
omarchy bar put "$PLUGIN_ID" --section right
printf 'Installed Startup Apps Manager and its bar button.\nOpen it from the rocket icon or run omarchy-startup-apps.\n'
