#pragma once

#include <windows.h>
#include <owh/platform/deadline.hpp>
#include <tlhelp32.h>

namespace overwolf_hook::platform {
/** Snapshot the modules of a process. ERROR_BAD_LENGTH means that the target
 * changed its module list meanwhile, which is normal while Overwolf starts, so
 * that case is retried. Returns INVALID_HANDLE_VALUE with the last error set. */
inline HANDLE module_snapshot(uint32_t pid) noexcept {
    const Deadline deadline(2000);
    for (;;) {
        const HANDLE snapshot =
            CreateToolhelp32Snapshot(TH32CS_SNAPMODULE | TH32CS_SNAPMODULE32, pid);
        if (snapshot != INVALID_HANDLE_VALUE || GetLastError() != ERROR_BAD_LENGTH ||
            deadline.expired())
            return snapshot;
        Sleep(1);
    }
}
} // namespace overwolf_hook::platform
