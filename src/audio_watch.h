#pragma once

#include <fcntl.h>
#include <signal.h>
#include <string_view>
#include <sys/prctl.h>
#include <unistd.h>

inline int startAudioWatcher(void (*resetSignals)() = nullptr) {
    int p[2];
    if (pipe2(p, O_CLOEXEC | O_NONBLOCK) < 0) return -1;
    const pid_t parent = getpid();
    const pid_t child = fork();
    if (child == 0) {
        if (resetSignals) resetSignals();
        prctl(PR_SET_PDEATHSIG, SIGTERM);
        if (getppid() != parent) _exit(127);
        dup2(p[1], STDOUT_FILENO);
        const int nul = open("/dev/null", O_WRONLY | O_CLOEXEC);
        if (nul >= 0) dup2(nul, STDERR_FILENO);
        execlp("pactl", "pactl", "subscribe", nullptr);
        _exit(127);
    }
    close(p[1]);
    if (child >= 0) return p[0];
    close(p[0]);
    return -1;
}

inline bool audioEventsChangeVolume(std::string_view events) {
    return events.find("on sink #") != std::string::npos || events.find("on server") != std::string::npos;
}
