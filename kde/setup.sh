#!/usr/bin/env bash
# Makes end4pC the desktop of a KDE Plasma session, or gives it back to KDE. Nothing is changed until you run `enable` (or answer Yes
# to the question the shell asks the first time it starts inside KDE).
#
#   kde/setup.sh status    on, off (you said no) or not asked yet
#   kde/setup.sh enable    take the desktop over (what changes is listed in kde/README.md); a backup is kept of every file it touches
#   kde/setup.sh disable   undo all of it: KDE's panel, notifications, polkit agent and shortcuts come back, and the shell stops asking
# Also available as `end4pC kde enable|disable|status`.
set -eu

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(dirname "$HERE")"
STATE="${XDG_STATE_HOME:-$HOME/.local/state}/end4pC"
MODE="$STATE/kde-mode"
CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}"
AUTOSTART="$CONFIG/autostart/end4pC.desktop"

say() { printf '  %s\n' "$*"; }
die() { echo "error: $*" >&2; exit 1; }
mode() { [ -f "$MODE" ] && tr -d '[:space:]' < "$MODE" || echo ask; }

backup_once() {  # backup_once file: a copy of what KDE had, kept the first time only
    local src="$1" dst="$STATE/$2"
    [ -e "$src" ] && [ ! -e "$dst" ] && cp -p "$src" "$dst" && say "backup: $src -> $dst"
    return 0
}

enable() {
    case "${XDG_CURRENT_DESKTOP:-}" in *KDE*) ;; *) die "this is not a KDE Plasma session (XDG_CURRENT_DESKTOP=${XDG_CURRENT_DESKTOP:-empty})" ;; esac
    for tool in python3 jq qdbus6 kscreen-doctor spectacle; do
        command -v "$tool" >/dev/null || say "warning: $tool is not installed (some features of the shell need it)"
    done
    mkdir -p "$STATE" "$CONFIG/autostart"
    echo "Taking the KDE desktop over:"
    backup_once "$CONFIG/plasma-org.kde.plasma.desktop-appletsrc" plasma-org.kde.plasma.desktop-appletsrc.backup
    backup_once "$CONFIG/plasmashellrc" plasmashellrc.backup
    backup_once "$CONFIG/kwinrc" kwinrc.backup
    backup_once "$CONFIG/kglobalshortcutsrc" kglobalshortcutsrc.backup
    backup_once "$CONFIG/kscreenlockerrc" kscreenlockerrc.backup
    if qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript 'panels().forEach(function (p) { p.remove(); });' >/dev/null 2>&1; then
        say "the KDE panel is removed (kde/restore-panel.sh or 'disable' puts it back)"
    else
        say "plasmashell is not running: the panel is left as it is (it can be removed later with 'enable')"
    fi
    cat > "$AUTOSTART" <<EOF
[Desktop Entry]
Type=Application
Name=end4pC shell
Comment=The end4pC shell on KDE Plasma
Exec=$ROOT/build/end4pC run
OnlyShowIn=KDE;
X-KDE-autostart-phase=2
EOF
    say "autostart: $AUTOSTART"
    echo on > "$MODE"
    say "mode: on. The shell now takes the KDE shortcuts, notifications and polkit agent, and keeps Plasma only for the wallpaper."
}

disable() {
    echo "Giving the desktop back to KDE:"
    pkill -TERM -f "[k]de-binds.py" 2>/dev/null || true
    sleep 1
    python3 "$HERE/../scripts/kde-binds.py" restore || true
    say "KDE shortcuts restored"
    if [ -e "$STATE/plasma-org.kde.plasma.desktop-appletsrc.backup" ]; then
        "$HERE/restore-panel.sh" || true
    else
        say "no copy of the panel was kept: nothing to restore"
    fi
    rm -f "$AUTOSTART"
    say "autostart removed"
    echo off > "$MODE"
    say "mode: off. The shell will not ask again; 'enable' turns it on."
}

case "${1:-status}" in
    status) mode ;;
    enable) enable ;;
    disable) disable ;;
    *) die "usage: kde/setup.sh status|enable|disable" ;;
esac
