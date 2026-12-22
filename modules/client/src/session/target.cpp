#include <windows.h>
#include "session/target.hpp"
#include <owh/platform/deadline.hpp>
#include <owh/platform/identity.hpp>
#include <owh/platform/result.hpp>
#include <tlhelp32.h>
#include <vector>
using namespace overwolf_hook::client::detail;

namespace overwolf_hook::client::detail {
Module module_in_process(uint32_t pid, std::wstring_view wanted) {
    // ERROR_BAD_LENGTH means that the target changed its module list during the
    // snapshot. This is normal while Overwolf starts, so repeat the call.
    const Deadline deadline(2000);
    HANDLE snapshot = INVALID_HANDLE_VALUE;
    while ((snapshot = CreateToolhelp32Snapshot(TH32CS_SNAPMODULE | TH32CS_SNAPMODULE32, pid)) ==
           INVALID_HANDLE_VALUE) {
        if (GetLastError() != ERROR_BAD_LENGTH || deadline.expired())
            return {};
        Sleep(1);
    }
    MODULEENTRY32W row{};
    row.dwSize = sizeof(row);
    Module found;
    if (Module32FirstW(snapshot, &row))
        do {
            if (_wcsicmp(row.szModule, std::wstring(wanted).c_str()) == 0) {
                found.base = reinterpret_cast<uintptr_t>(row.modBaseAddr);
                found.path = row.szExePath;
                break;
            }
        } while (Module32NextW(snapshot, &row));
    CloseHandle(snapshot);
    return found;
}

} // namespace overwolf_hook::client::detail
