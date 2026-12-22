// Offline check of one unpacked Overwolf version directory. Maps the DLLs as
// non-executable images and runs the SDK's own resolvers on them. Overwolf code
// is never executed.
#include <cstdio>
#include <cstring>
#include <exception>
#include <filesystem>
#include <functional>
#include <owh/overwolf/overlays/startup_bridge.hpp>
#include <owh/overwolf/provider_sources.hpp>
#include <owh/overwolf/signatures/event_resolver.hpp>
#include <owh/overwolf/signatures/resolver.hpp>
#include <owh/platform/handle.hpp>
#include <owh/platform/result.hpp>
#include <stdexcept>
#include <string>
#include <vector>

using namespace overwolf_hook;
namespace {
struct MappedDll {
    Handle file, mapping;
    uint8_t *view = nullptr;
    std::vector<uint8_t> image;

    explicit MappedDll(const std::filesystem::path &path)
        : file(CreateFileW(path.c_str(), GENERIC_READ, FILE_SHARE_READ, nullptr, OPEN_EXISTING, 0,
                           nullptr)),
          mapping(file ? CreateFileMappingW(file.get(), nullptr, PAGE_READONLY | SEC_IMAGE_NO_EXECUTE,
                                            0, 0, nullptr)
                       : nullptr) {
        if (mapping)
            view = static_cast<uint8_t *>(MapViewOfFile(mapping.get(), FILE_MAP_READ, 0, 0, 0));
        if (!view)
            throw std::runtime_error("cannot map " + path.filename().string() + " (Win32 " +
                                     std::to_string(GetLastError()) + ")");
        // Copy region by region: an image view can contain unreadable gaps.
        MEMORY_BASIC_INFORMATION region{};
        for (auto *at = view; VirtualQuery(at, &region, sizeof(region)) &&
                              region.AllocationBase == view;
             at += region.RegionSize) {
            const size_t offset = static_cast<size_t>(at - view);
            image.resize(offset + region.RegionSize);
            if (region.State == MEM_COMMIT && !(region.Protect & (PAGE_NOACCESS | PAGE_GUARD)))
                std::memcpy(image.data() + offset, at, region.RegionSize);
        }
    }
    ~MappedDll() {
        if (view)
            UnmapViewOfFile(view);
    }
    MappedDll(const MappedDll &) = delete;
    MappedDll &operator=(const MappedDll &) = delete;
};

bool resolves(const std::function<size_t()> &resolve) {
    try {
        return resolve() != 0;
    } catch (const Failure &) {
        return false;
    }
}
} // namespace

// Exit codes: 0 no problems found, 1 problems found, 2 inspection incomplete.
int wmain(int argc, wchar_t **argv) {
    if (argc != 2) {
        std::fputs("Usage: owh_compat_check <Overwolf version directory>\n", stderr);
        return 2;
    }
    try {
        const std::filesystem::path directory = argv[1];
        const MappedDll agent(directory / L"OWAgent.dll");
        const MappedDll consumer(directory / L"OWGameEventsConsumer.dll");
        const MappedDll server(directory / L"OWServer.dll");
        const auto profile =
            overwolf::resolve_loaded_profile(reinterpret_cast<HMODULE>(agent.view));
        const struct {
            const char *name;
            bool passed;
        } checks[] = {
            {"overlay_common", profile.common},
            {"overlay_lifecycle", profile.lifecycle},
            {"overlay_pixel_buffer", profile.pixel_buffer_source},
            {"overlay_shared_texture", profile.shared_texture_source},
            {"startup_bridge", overwolf::startup_import_offset(server.image) != 0},
            {"game_events", resolves([&] {
                 return overwolf::signatures::events::event_dispatcher_offset(consumer.image);
             })},
            {"game_state",
             resolves([&] { return overwolf::provider_registry_head_offset(consumer.image); })},
        };
        bool passed = true;
        std::fputs("{\"checks\":{", stdout);
        for (const auto &check : checks) {
            std::printf("%s\"%s\":%s", &check == checks ? "" : ",", check.name,
                        check.passed ? "true" : "false");
            passed &= check.passed;
        }
        std::printf("},\"passed\":%s}\n", passed ? "true" : "false");
        return passed ? 0 : 1;
    } catch (const std::exception &error) {
        std::fprintf(stderr, "Inspection incomplete: %s\n", error.what());
        return 2;
    }
}
