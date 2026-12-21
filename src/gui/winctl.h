// Minimize and maximize buttons for the shell's own windows (Play3r, Fil3s, Settings...). Those windows draw their own header with a close
// button; the compositors the shell runs on tile or float windows by themselves, but on KDE Plasma (KWin) nothing else gives a window these
// two buttons, so there they get two round buttons beside the close one. Everywhere else nothing is added.
// Included (outside the anonymous namespace) after xdg-shell-client-protocol.h.
#pragma once

#include <cairo.h>
#include <cmath>
#include <cstdlib>
#include <string>
#include <wayland-client.h>

namespace winctl {

constexpr double kGap = 6;  // the space between the round buttons of every header

// True on KDE Plasma, and not under Hyprland (a nested session can carry both variables).
inline bool wanted() {
    static const bool on = [] {
        const char* desktop = std::getenv("XDG_CURRENT_DESKTOP");
        const char* hypr = std::getenv("HYPRLAND_INSTANCE_SIGNATURE");
        return desktop && std::string(desktop).find("KDE") != std::string::npos && !(hypr && *hypr);
    }();
    return on;
}

inline bool maximized = false;  // the state the compositor last reported for this window
inline bool fullscreen = false;
constexpr double kCorner = 36;  // the radius of a floating window's corners (the one of Tools)

// From xdg_toplevel.configure: the window is maximized when its states include it.
inline void track(const wl_array* states) {
    bool now = false, full = false;
    if (states)
        for (const uint32_t* s = static_cast<const uint32_t*>(states->data); reinterpret_cast<const char*>(s) < static_cast<const char*>(states->data) + states->size; s++) {
            if (*s == XDG_TOPLEVEL_STATE_MAXIMIZED) now = true;
            if (*s == XDG_TOPLEVEL_STATE_FULLSCREEN) full = true;
        }
    maximized = now;
    fullscreen = full;
}

// The corner radius a window draws: `radius` while it floats, none while it is maximized or fullscreen (only where the buttons are
// wanted: elsewhere the compositor decides).
inline double cornerRadius(double radius) { return wanted() && (maximized || fullscreen) ? 0 : radius; }

// The outline of a window's background. On KDE, KWin does not round the corners of a window, so a floating one rounds its own (the
// corners go transparent first); maximized, fullscreen, or on any other compositor it is the plain rectangle.
inline void windowPath(cairo_t* cr, double w, double h) {
    const double r = wanted() ? cornerRadius(kCorner) : 0;
    if (r <= 0) { cairo_rectangle(cr, 0, 0, w, h); return; }
    cairo_save(cr);
    cairo_set_operator(cr, CAIRO_OPERATOR_CLEAR);
    cairo_paint(cr);
    cairo_restore(cr);
    cairo_new_sub_path(cr);
    cairo_arc(cr, w - r, r, r, -M_PI / 2, 0);
    cairo_arc(cr, w - r, h - r, r, 0, M_PI / 2);
    cairo_arc(cr, r, h - r, r, M_PI / 2, M_PI);
    cairo_arc(cr, r, r, r, M_PI, 3 * M_PI / 2);
    cairo_close_path(cr);
}

inline void minimize(xdg_toplevel* toplevel) {
    if (toplevel) xdg_toplevel_set_minimized(toplevel);
}

inline void toggleMaximize(xdg_toplevel* toplevel) {
    if (!toplevel) return;
    if (maximized) xdg_toplevel_unset_maximized(toplevel);
    else xdg_toplevel_set_maximized(toplevel);
}

// Draws the two buttons from the right edge inwards: `rx` is where the first one goes (just left of the close button); it moves left
// past both, so what the header draws next lands beside them. `draw(x, id, icon)` is the window's own round button.
template <class Draw>
void buttons(double& rx, double size, int minimizeId, int maximizeId, Draw&& draw) {
    if (!wanted()) return;
    draw(rx, maximizeId, maximized ? "minimize-square-minimalistic" : "maximize-square-minimalistic");
    rx -= size + kGap;
    draw(rx, minimizeId, "minus-circle");
    rx -= size + kGap;
}

// The width both buttons take, with their gaps (0 where they are not drawn).
inline double reserved(double size) { return wanted() ? 2 * (size + kGap) : 0; }

}  // namespace winctl
