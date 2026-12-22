import dev.sxlver.overwolfhook.NativeFailure
import dev.sxlver.overwolfhook.OverwolfHook
import dev.sxlver.overwolfhook.PixelBufferOverlay
import dev.sxlver.overwolfhook.kotlin.overlays
import dev.sxlver.overwolfhook.model.OverlaySpec
import dev.sxlver.overwolfhook.model.OwhConstants

private fun publishPanel(
    overlay: PixelBufferOverlay, width: Int, height: Int,
) {
    val rowBytes = width * 4
    val image = ByteArray(rowBytes * height)
    for (y in 16 until height - 16) {
        for (x in 16 until width - 16) {
            val pixel = y * rowBytes + x * 4
            image[pixel] = 0x20
            image[pixel + 1] = 0x80.toByte()
            image[pixel + 2] = 0xff.toByte()
            image[pixel + 3] = 0xff.toByte()
        }
    }
    overlay.submit(image)
}

// Overwolf loads its overlay component some time after attach. Retry for up to
// 30 seconds while it is not ready; report every other failure at once.
private fun createWhenReady(sdk: OverwolfHook, spec: OverlaySpec): PixelBufferOverlay {
    var attempt = 0
    while (true) {
        try {
            return sdk.overlays.createPixelBuffer(spec)
        } catch (failure: NativeFailure) {
            if (failure.statusCode() != OwhConstants.OWH_AGENT_NOT_READY.toInt() ||
                attempt++ == 300) throw failure
        }
        Thread.sleep(100)
    }
}

fun main() {
    OverwolfHook.open().use { sdk ->
        // Restart mode may close and relaunch Overwolf; see the starter README.
        sdk.attach()
        try {
            val width = 256
            val height = 128
            val spec = OverlaySpec().setWidth(width.toLong())
                .setHeight(height.toLong())
                .setLeft(64).setTop(64)
            createWhenReady(sdk, spec).use { overlay ->
                publishPanel(overlay, width, height)
                println("Image submitted. Check the game window, " +
                    "then press Enter to close.")
                readlnOrNull()
            }
        } finally {
            sdk.detach()
        }
    }
}
