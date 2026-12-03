/*
 * Kingdom Chat: playback speed for voice messages (1x, 1.5x, 2x).
 * Added on top of Element Classic by apply_branding.py. AGPL-3.0, same as Element.
 */

package im.vector.app.features.voice

import android.content.Context

object VoicePlaybackSpeed {
    private const val PREFS = "kingdom_chat"
    private const val KEY = "voice_playback_speed"
    private val SPEEDS = floatArrayOf(1f, 1.5f, 2f)

    @Volatile
    var speed: Float = 1f
        private set

    @Volatile
    private var loaded = false

    fun load(context: Context) {
        if (loaded) return
        loaded = true
        val saved = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getFloat(KEY, 1f)
        speed = if (SPEEDS.any { it == saved }) saved else 1f
    }

    fun cycle(context: Context): Float {
        load(context)
        val index = SPEEDS.indexOfFirst { it == speed }
        speed = SPEEDS[(index + 1) % SPEEDS.size]
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putFloat(KEY, speed).apply()
        return speed
    }

    fun label(): String = when (speed) {
        1.5f -> "1.5x"
        2f -> "2x"
        else -> "1x"
    }
}
