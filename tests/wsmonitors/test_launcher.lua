-- Run from the repository root with lua tests/wsmonitors/test_launcher.lua.
-- Exercise the real layer callback without loading the user's binds or rules.
local closed, deferred, focused, restored
local function noop() end
local hl = {
    layer_rule = noop, window_rule = noop,
    on = function(event, fn) if event == "layer.closed" then closed = fn end end,
    timer = function(fn, opts)
        assert(opts.type == "oneshot" and opts.timeout > 0)
        deferred = fn
    end,
    get_active_monitor = function() return focused end,
    dsp = { workspace = { toggle_special = function(name) return name end } },
    dispatch = function(name) restored = name end,
}
local env = setmetatable({ hl = hl, dofile = noop, io = { open = noop } }, { __index = _G })
assert(loadfile("hyprland/end4pC.lua", "t", env))()
assert(closed, "missing launcher close handler")

local empty = { is_empty = true, name = "Notes", addressable_name = "special:notes" }
local function close(special, change, namespace, unfocused)
    local monitor = { focused = not unfocused, active_workspace = {}, active_special_workspace = special }
    deferred, restored, focused = nil, nil, monitor
    closed({ namespace = namespace or "end4pC-launcher", monitor = monitor })
    assert(not restored, "wait for Hyprland to finish restoring focus")
    monitor.active_special_workspace = nil
    if change then change(monitor) end
    if deferred then deferred() end
    return restored
end

assert(close(empty) == "notes")
assert(close({ is_empty = true, name = "special:special" }) == "special")
assert(not close(nil))
assert(not close({ is_empty = false, name = "special:notes" }))
assert(not close(empty, nil, "end4pC-bar"))
assert(not close(empty, nil, nil, true))
assert(not close(empty, function(m) m.active_special_workspace = empty end))
assert(not close(empty, function(m) m.active_special_workspace = { name = "special:other" } end))
assert(not close(empty, function(m) m.active_workspace = {} end))
assert(not close(empty, function() focused = {} end))
assert(not close(empty, function() focused = nil end))
