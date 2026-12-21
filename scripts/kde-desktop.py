#!/usr/bin/env python3
"""KDE Plasma: gives plasmashell the shell's wallpaper, so KWin's Overview (which draws Plasma's wallpaper, not the shell's layer
surface) shows the same picture. Plasma's desktop icons are pointed at an empty folder, and its volume/brightness pop-ups are turned off. The lock screen of Plasma gets the same picture.

  kde-desktop.py start [image]   start plasmashell (after the shell took the notification and polkit names), then set the wallpaper
  kde-desktop.py wallpaper [image]   set the wallpaper (the image defaults to the one in ~/.local/state/end4pC/wallpaper.txt)
"""
import json
import os
import subprocess
import sys
import time
import urllib.parse

STATE = os.path.join(os.environ.get("XDG_STATE_HOME", os.path.expanduser("~/.local/state")), "end4pC")
IMAGES = (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".avif", ".jxl")
WAIT_SECONDS = 30


def plasma_up():
    out = subprocess.run(["qdbus6", "org.kde.plasmashell"], capture_output=True, text=True).stdout
    return "/PlasmaShell" in out


def wallpaper_path(arg):
    if arg:
        return arg
    try:
        with open(os.path.join(STATE, "wallpaper.txt")) as f:
            return f.readline().strip()
    except OSError:
        return ""


def apply(image):
    empty = os.path.join(STATE, "no-desktop-icons")
    os.makedirs(empty, exist_ok=True)
    url = lambda p: json.dumps("file://" + urllib.parse.quote(p))
    script = "desktops().forEach(function (d) {\n"
    script += f'  d.currentConfigGroup = ["General"]; d.writeConfig("url", {url(empty)});\n'
    if image.lower().endswith(IMAGES) and os.path.isfile(image):
        script += '  d.wallpaperPlugin = "org.kde.image"; d.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];\n'
        script += f'  d.writeConfig("Image", {url(image)}); d.reloadConfig();\n'
    script += "});"
    subprocess.run(["qdbus6", "org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell.evaluateScript", script],
                   capture_output=True, text=True)


def lock_screen_wallpaper(image):
    """Plasma's lock screen reads its picture from kscreenlockerrc each time it locks."""
    if not (image.lower().endswith(IMAGES) and os.path.isfile(image)):
        return
    base = ["kwriteconfig6", "--file", "kscreenlockerrc", "--group", "Greeter"]
    subprocess.run(base + ["--key", "WallpaperPlugin", "org.kde.image"], capture_output=True)
    subprocess.run(base + ["--group", "Wallpaper", "--group", "org.kde.image", "--group", "General",
                           "--key", "Image", "file://" + urllib.parse.quote(image)], capture_output=True)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "wallpaper"
    image = wallpaper_path(sys.argv[2] if len(sys.argv) > 2 else "")
    if cmd == "start":
        # Plasma's volume and brightness pop-ups would show beside the shell's own (read when plasmashell starts)
        for rc in ("plasmashellrc", "plasmarc"):
            subprocess.run(["kwriteconfig6", "--file", rc, "--group", "OSD", "--key", "Enabled", "false"], capture_output=True)
        subprocess.run(["systemctl", "--user", "start", "plasma-plasmashell.service"], capture_output=True)
    deadline = time.time() + WAIT_SECONDS
    while not plasma_up():
        if time.time() > deadline:
            sys.exit("plasmashell did not come up")
        time.sleep(0.5)
    apply(image)
    lock_screen_wallpaper(image)


if __name__ == "__main__":
    main()
