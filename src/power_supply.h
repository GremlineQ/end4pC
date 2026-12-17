#pragma once

#include <algorithm>
#include <charconv>
#include <filesystem>
#include <fstream>
#include <string>
#include <cstring>
#include <linux/netlink.h>
#include <sys/socket.h>
#include <unistd.h>

struct SystemBattery {
    bool present = false, charging = false, full = false, plugged = false;
    int percent = 0;

    bool operator==(const SystemBattery&) const = default;
};

inline SystemBattery readSystemBattery() {
    SystemBattery battery;
    std::error_code ec;
    for (const auto& e : std::filesystem::directory_iterator("/sys/class/power_supply", ec)) {
        auto rd = [&](const char* f) { std::ifstream in(e.path() / f); std::string v; std::getline(in, v); return v; };
        const std::string type = rd("type");
        if (type != "Battery") {
            if (!battery.plugged && (type == "Mains" || rd("scope") == "System"))
                battery.plugged = rd("online") == "1";
            continue;
        }
        if (battery.present || rd("scope") == "Device" || rd("present") == "0") continue;
        const std::string cap = rd("capacity"), st = rd("status");
        if (cap.empty() || cap.find_first_not_of("0123456789") != std::string::npos) continue;
        battery.present = true;
        int percentage = 0;
        const auto parsed = std::from_chars(cap.data(), cap.data() + cap.size(), percentage);
        battery.percent = parsed.ec == std::errc{} ? std::min(percentage, 100) : 100;
        battery.charging = st == "Charging";
        battery.full = st == "Full";
        battery.plugged |= battery.charging || battery.full;
    }
    return battery;
}

inline int startPowerWatcher() {
    int fd = socket(AF_NETLINK, SOCK_DGRAM | SOCK_NONBLOCK | SOCK_CLOEXEC, NETLINK_KOBJECT_UEVENT);
    if (fd < 0) return -1;
    sockaddr_nl sa{};
    sa.nl_family = AF_NETLINK;
    sa.nl_groups = 1;
    if (bind(fd, reinterpret_cast<sockaddr*>(&sa), sizeof sa) < 0) { close(fd); return -1; }
    return fd;
}
inline bool powerEventsPending(int fd) {
    bool power = false;
    char buf[8193];
    for (;;) {
        const ssize_t n = recv(fd, buf, sizeof buf - 1, 0);
        if (n <= 0) break;
        buf[n] = 0;
        for (const char* p = buf; p < buf + n; p += std::strlen(p) + 1)
            if (std::strcmp(p, "SUBSYSTEM=power_supply") == 0) { power = true; break; }
    }
    return power;
}
