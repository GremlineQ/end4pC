// KWin script run by scripts/kwin-watch.py: sends the state of the desktop (virtual desktops, windows in focus order, the active
// window) over D-Bus to the shell's helper after every change. Loaded through org.kde.kwin.Scripting, so it runs inside KWin.
// Only the windows a task manager would list are sent: the shell's own layer surfaces (bars, panels) have skipTaskbar set.

var DEST = "org.end4pC.KWinWatch";
var watched = {};
var lastSent = "";

function isTask(w) {
    return !w.skipTaskbar && (w.normalWindow || w.dialog);
}

// The virtual desktop number of a window: 0 when it shows on every desktop.
function deskOf(w) {
    if (w.onAllDesktops || w.desktops.length === 0) return 0;
    return w.desktops[0].x11DesktopNumber;
}

// Front to back: the active window first, then the stacking order from the top.
function focusOrder() {
    var order = workspace.stackingOrder.slice().reverse();
    var active = workspace.activeWindow;
    if (active) order = [active].concat(order.filter(function (w) { return w !== active; }));
    return order.filter(function (w) { return !removed[String(w.internalId)] && isTask(w); });
}

// windowRemoved fires while the window is still in the lists: those ids are left out of what is sent.
var removed = {};

function snapshot() {
    var active = workspace.activeWindow;
    var windows = focusOrder().map(function (w, rank) {
        return {
            id: String(w.internalId),
            cls: w.resourceClass,
            title: w.caption,
            pid: w.pid,
            desk: deskOf(w),
            rank: rank,
            fs: w.fullScreen,
            min: w.minimized,
            out: w.output ? w.output.name : ""
        };
    });
    return JSON.stringify({
        kde: 1,
        count: workspace.desktops.length,
        current: workspace.currentDesktop.x11DesktopNumber,
        active: active && isTask(active) ? String(active.internalId) : "",
        windows: windows
    });
}

function send() {
    var text = snapshot();
    if (text === lastSent) return;
    lastSent = text;
    callDBus(DEST, "/", DEST, "state", text);
}

function watch(w) {
    var key = String(w.internalId);
    if (watched[key]) return;
    watched[key] = true;
    w.captionChanged.connect(send);
    if (w.windowClassChanged) w.windowClassChanged.connect(send);
    w.desktopsChanged.connect(send);
    w.minimizedChanged.connect(send);
    w.fullScreenChanged.connect(send);
    w.outputChanged.connect(send);
}

workspace.windowList().forEach(watch);
workspace.windowAdded.connect(function (w) { watch(w); send(); });
workspace.windowRemoved.connect(function (w) { removed[String(w.internalId)] = true; delete watched[String(w.internalId)]; send(); });
workspace.windowActivated.connect(send);
workspace.currentDesktopChanged.connect(send);
workspace.desktopsChanged.connect(send);
send();
