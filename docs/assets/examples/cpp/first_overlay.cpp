#include <chrono>
#include <iostream>
#include <thread>
#include <vector>
#include <overwolf_hook/overwolf_hook.hpp>

// Overwolf loads its overlay component some time after attach. Retry for up to
// 30 seconds while it is not ready; report every other failure at once.
static auto create_when_ready(overwolf_hook::OverwolfHook &sdk,
                              const owh_overlay_spec &spec) {
    for (int attempt = 0;; ++attempt) {
        try {
            return sdk.overlays().create_pixel_buffer(spec);
        } catch (const overwolf_hook::NativeError &failure) {
            if (failure.result().status != OWH_AGENT_NOT_READY ||
                attempt == 300)
                throw;
        }
        std::this_thread::sleep_for(std::chrono::milliseconds(100));
    }
}

int main() {
    try {
        auto sdk = overwolf_hook::OverwolfHook::open();
        sdk.attach(); // Default restart: run before entering the game.
        owh_overlay_spec spec{};
        owh_overlay_spec_init(&spec);
        spec.width = 256;
        spec.height = 128;
        spec.left = 64;
        spec.top = 64;
        auto overlay = create_when_ready(sdk, spec);
        std::vector<std::byte> pixels(spec.width * spec.height * 4);
        for (uint32_t y = 16; y < 112; ++y) {
            for (uint32_t x = 16; x < 240; ++x) {
                auto offset =
                    static_cast<size_t>(y) * spec.width * 4 + x * 4;
                pixels[offset] = std::byte{0x20};     // B
                pixels[offset + 1] = std::byte{0x80}; // G
                pixels[offset + 2] = std::byte{0xff}; // R
                pixels[offset + 3] = std::byte{0xff}; // A
            }
        }
        overlay.submit(pixels);
        std::cout << "Image submitted. Check the game window, "
                     "then press Enter to close.\n";
        std::cin.get();
        overlay.close();
        sdk.detach();
    } catch (const std::exception &failure) {
        std::cerr << failure.what() << '\n';
        return 1;
    }
}
