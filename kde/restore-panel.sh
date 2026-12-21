#!/usr/bin/env bash
# Puts the KDE panel back: the copy of plasma's layout that the shell's KDE setup saved before it removed the panel.
# Usage: kde/restore-panel.sh   (it restarts plasmashell)
set -eu
state="${XDG_STATE_HOME:-$HOME/.local/state}/end4pC"
src="$state/plasma-org.kde.plasma.desktop-appletsrc.backup"
[ -e "$src" ] || { echo "no backup at $src" >&2; exit 1; }
kquitapp6 plasmashell 2>/dev/null || true
sleep 1
cp -p "$src" "$HOME/.config/plasma-org.kde.plasma.desktop-appletsrc"
[ -e "$state/plasmashellrc.backup" ] && cp -p "$state/plasmashellrc.backup" "$HOME/.config/plasmashellrc"
for rc in plasmashellrc plasmarc; do kwriteconfig6 --file "$rc" --group OSD --key Enabled true; done
systemctl --user start plasma-polkit-agent.service 2>/dev/null || true
setsid plasmashell >/dev/null 2>&1 &
echo "panel restored (the shell's notifications and polkit agent give way to Plasma's until it runs again)"
