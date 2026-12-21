#!/usr/bin/env python3
"""KDE Plasma (KWin) backend of the end4pC shell.

  kwin-watch.py watch            run beside the shell: load kwin-watch.js into KWin, keep the state in
                                 $XDG_RUNTIME_DIR/end4pC-kwin.json and print one JSON line on stdout after every change
  kwin-watch.py focus <id>       raise and focus a window (its internal id, as the state lists it)
  kwin-watch.py minimize <id>    minimize a window
  kwin-watch.py close <id>       close a window

KWin has no window list on D-Bus, so a script inside KWin sends it. Desktops can also be read and changed through
org.kde.KWin; the shell does that with qdbus6.
"""
import os
import re
import signal
import sys

from gi.repository import Gio, GLib

try:  # GLib 2.80 moved the unix helpers
    from gi.repository import GLibUnix
    unix_signal_add = GLibUnix.signal_add
except ImportError:
    unix_signal_add = GLib.unix_signal_add

SERVICE = "org.end4pC.KWinWatch"
SCRIPT_NAME = "end4pC-watch"
HERE = os.path.dirname(os.path.abspath(__file__))
RUNTIME = os.environ.get("XDG_RUNTIME_DIR") or "/tmp"
STATE_FILE = os.path.join(RUNTIME, "end4pC-kwin.json")
WINDOW_ID = re.compile(r"^\{[0-9a-fA-F-]+\}$")

INTERFACE_XML = f"""<node><interface name="{SERVICE}">
  <method name="state"><arg type="s" direction="in"/></method>
</interface></node>"""

ACTIONS = {
    "focus": "w.minimized = false; workspace.activeWindow = w;",
    "minimize": "w.minimized = true;",
    "close": "w.closeWindow();",
}


def kwin_call(path, interface, method, params, reply_type):
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    result = bus.call_sync("org.kde.KWin", path, interface, method, params,
                           GLib.VariantType(reply_type) if reply_type else None,
                           Gio.DBusCallFlags.NONE, 3000, None)
    return result.unpack() if result else None


def unload_script(name):
    try:
        kwin_call("/Scripting", "org.kde.kwin.Scripting", "unloadScript", GLib.Variant("(s)", (name,)), "(b)")
    except GLib.Error:
        pass


def run_script(path, name):
    """Load a KWin script file and start it."""
    unload_script(name)
    (script_id,) = kwin_call("/Scripting", "org.kde.kwin.Scripting", "loadScript", GLib.Variant("(ss)", (path, name)), "(i)")
    if script_id < 0:
        raise RuntimeError("KWin did not load " + path)
    kwin_call(f"/Scripting/Script{script_id}", "org.kde.kwin.Script", "run", None, None)


def write_state(text):
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w") as f:
        f.write(text)
    os.replace(tmp, STATE_FILE)


def watch():
    loop = GLib.MainLoop()
    last = [""]

    def stop(*_):
        unload_script(SCRIPT_NAME)
        loop.quit()
        return False

    def on_call(conn, sender, path, iface, method, params, invocation):
        text = params.unpack()[0]
        invocation.return_value(None)
        if text == last[0]:
            return
        last[0] = text
        write_state(text)
        try:
            sys.stdout.write(text + "\n")
            sys.stdout.flush()
        except (BrokenPipeError, ValueError):
            stop()  # the shell is gone

    def on_bus(conn, name):
        node = Gio.DBusNodeInfo.new_for_xml(INTERFACE_XML)
        conn.register_object("/", node.interfaces[0], on_call, None, None)

    def on_name(conn, name):
        try:
            run_script(os.path.join(HERE, "kwin-watch.js"), SCRIPT_NAME)
        except (GLib.Error, RuntimeError) as err:
            print("kwin-watch:", err, file=sys.stderr)
            loop.quit()

    def on_lost(conn, name):
        print("kwin-watch: another watcher owns", SERVICE, file=sys.stderr)
        loop.quit()

    unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, stop)
    unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGINT, stop)
    Gio.bus_own_name(Gio.BusType.SESSION, SERVICE, Gio.BusNameOwnerFlags.NONE, on_bus, on_name, on_lost)
    loop.run()
    unload_script(SCRIPT_NAME)
    return 0


def act(action, window_id):
    if action not in ACTIONS or not WINDOW_ID.match(window_id):
        print("usage: kwin-watch.py focus|minimize|close {window-id}", file=sys.stderr)
        return 2
    path = os.path.join(RUNTIME, f"end4pC-kwin-{action}.js")
    with open(path, "w") as f:
        f.write('workspace.windowList().forEach(function (w) {\n'
                f'  if (String(w.internalId) === "{window_id}") {{ {ACTIONS[action]} }}\n'
                '});\n')
    name = f"end4pC-{action}"
    run_script(path, name)
    GLib.timeout_add(300, lambda: (unload_script(name), os.unlink(path), False)[2])
    ctx = GLib.MainContext.default()
    end = GLib.get_monotonic_time() + 500000
    while GLib.get_monotonic_time() < end:
        ctx.iteration(False)
    return 0


def main(argv):
    if len(argv) >= 2 and argv[1] == "watch":
        return watch()
    if len(argv) == 3:
        return act(argv[1], argv[2])
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
