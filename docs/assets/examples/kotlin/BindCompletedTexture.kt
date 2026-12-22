package examples.overlays

import dev.sxlver.overwolfhook.NativeFailure
import dev.sxlver.overwolfhook.OverwolfHook
import dev.sxlver.overwolfhook.SharedTextureOverlay
import dev.sxlver.overwolfhook.kotlin.overlays
import dev.sxlver.overwolfhook.model.ClientOptions
import dev.sxlver.overwolfhook.model.LegacySharedTexture
import dev.sxlver.overwolfhook.model.OverlaySpec
import dev.sxlver.overwolfhook.model.OwhConstants

// --8<-- [start:create]
// Overwolf loads its overlay component some time after attach. Retry for up to
// 30 seconds while it is not ready; report every other failure at once.
private fun createWhenReady(
    sdk: OverwolfHook, spec: OverlaySpec, texture: LegacySharedTexture,
): SharedTextureOverlay {
    var attempt = 0
    while (true) {
        try {
            return sdk.overlays.createSharedTexture(spec, texture)
        } catch (failure: NativeFailure) {
            if (failure.statusCode() != OwhConstants.OWH_AGENT_NOT_READY.toInt() ||
                attempt++ == 300) throw failure
        }
        Thread.sleep(100)
    }
}
// --8<-- [end:create]

/** Takes ownership of one completed, unchanged renderer allocation. */
fun showCompletedTexture(
    allocationOwner: AutoCloseable,
    tokenBits: Long,
    luidLow: Long,
    luidHigh: Int,
    width: Int,
    height: Int,
) {
    // The owner's close() releases its native texture/device references.
    allocationOwner.use {
        OverwolfHook.open().use { sdk ->
            // --8<-- [start:attach]
            sdk.attach(ClientOptions().setExperimentalFeatures(
                OwhConstants.OWH_EXPERIMENTAL_D3D11_SHARED_TEXTURE))
            // --8<-- [end:attach]
            try {
                // --8<-- [start:binding]
                val spec = OverlaySpec().setWidth(width.toLong())
                    .setHeight(height.toLong()).setLeft(64).setTop(64)
                val texture = LegacySharedTexture()
                    .setLegacySharedToken(tokenBits)
                    .setAdapterLuidLow(luidLow)
                    .setAdapterLuidHigh(luidHigh)
                // --8<-- [end:binding]
                // --8<-- [start:scope]
                createWhenReady(sdk, spec, texture).use {
                    println("Texture accepted. Enter the game, then " +
                        "press Enter here to close.")
                    readlnOrNull()
                } // Close overlay before allocationOwner releases its texture.
                // --8<-- [end:scope]
            } finally {
                sdk.detach()
            }
        }
    }
}
