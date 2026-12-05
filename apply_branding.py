#!/usr/bin/env python3
"""Turn an Element Classic (element-android) checkout into Kingdom Chat.

Usage: python3 apply_branding.py <this-repo-folder> <element-android-folder>

Every change is checked: if Element moves a file or line in a future version,
the build stops here with a clear message instead of producing a half-branded app.
"""
import json
import re
import shutil
import sys
from pathlib import Path

KIT = Path(sys.argv[1]).resolve()
EL = Path(sys.argv[2]).resolve()
BR = KIT / "branding"

APP_ID = "com.kingdomlifeministry.chat"
APP_NAME = "Kingdom Chat"
HOMESERVER = "https://chat.kingdom-life-ministry.com"
SERVER_NAME = "chat.kingdom-life-ministry.com"
PUSH_URL = "https://push.kingdom-life-ministry.com/_matrix/push/v1/notify"
PUSHER_APP_ID = "com.kingdomlifeministry.chat.android"

# Kingdom Chat colors
NIGHT, INDIGO, PURPLE, GOLD = "#0F0B24", "#1B1640", "#4B2A86", "#D9B45A"
CREAM_BG, CREAM_SURFACE = "#FBF7EE", "#F3EBDA"


def fail(msg):
    sys.exit(f"\n*** Kingdom Chat branding stopped: {msg}\n")


def edit(rel, pairs, count_check=True):
    """Replace exact text in a file. Each old text must be found."""
    path = EL / rel
    if not path.exists():
        fail(f"{rel} not found")
    text = path.read_text(encoding="utf-8")
    for old, new in pairs:
        if old not in text:
            if count_check:
                fail(f"could not find this text in {rel}:\n  {old}")
            continue
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")
    print(f"  edited {rel}")


def set_string(rel, name, value):
    """Set the text of <string name="..."> in an Android strings file."""
    path = EL / rel
    text = path.read_text(encoding="utf-8")
    value = value.replace("'", "\\'")
    pattern = re.compile(r'(<string(?: [^>]*)? name="%s"(?: [^>]*)?>)(.*?)(</string>)' % re.escape(name), re.S)
    text, n = pattern.subn(lambda m: m.group(1) + value + m.group(3), text)
    if n == 0:
        fail(f'string "{name}" not found in {rel}')
    path.write_text(text, encoding="utf-8")


def copy(src, rel):
    dst = EL / rel
    if not dst.parent.exists():
        fail(f"folder for {rel} not found")
    shutil.copyfile(src, dst)
    print(f"  copied {src.name} -> {rel}")


print("Applying Kingdom Chat branding...")

# 1. App id and name
edit("vector-app/build.gradle", [
    ('applicationId "im.vector.app"', f'applicationId "{APP_ID}"'),
    ('resValue "string", "app_name", "Element Classic - dbg"', f'resValue "string", "app_name", "{APP_NAME} - dbg"'),
    ('resValue "string", "app_name", "Element Classic"', f'resValue "string", "app_name", "{APP_NAME}"'),
])

# 2. Server, push gateway and links
cfg = "vector-config/src/main/res/values/config.xml"
edit(cfg, [
    ('<string name="matrix_org_server_url" translatable="false">https://matrix.org</string>',
     f'<string name="matrix_org_server_url" translatable="false">{HOMESERVER}</string>'),
    ('<string name="pusher_http_url" translatable="false">https://matrix.org/_matrix/push/v1/notify</string>',
     f'<string name="pusher_http_url" translatable="false">{PUSH_URL}</string>'),
    ('<string name="pusher_app_id" translatable="false">im.vector.app.android</string>',
     f'<string name="pusher_app_id" translatable="false">{PUSHER_APP_ID}</string>'),
    ('<item>matrix.org</item>\n        <item>gitter.im</item>', f'<item>{SERVER_NAME}</item>'),
    ('<item>app.element.io</item>', '<item>kingdomchat.kingdom-life-ministry.com</item>\n        <item>app.element.io</item>'),
])

# 3. Colors: gold accent on dark, royal purple accent on light, Kingdom backgrounds
pal = "library/ui-styles/src/main/res/values/palette_mobile.xml"
edit(pal, [
    ('<color name="element_accent_light">@color/palette_element_green</color>', f'<color name="element_accent_light">{PURPLE}</color>'),
    ('<color name="element_accent_dark">@color/palette_element_green</color>', f'<color name="element_accent_dark">{GOLD}</color>'),
    ('<color name="element_system_light">@color/palette_gray_25</color>', f'<color name="element_system_light">{CREAM_SURFACE}</color>'),
    ('<color name="element_system_dark">@color/palette_black_950</color>', f'<color name="element_system_dark">{INDIGO}</color>'),
    ('<color name="element_background_light">@color/palette_white</color>', f'<color name="element_background_light">{CREAM_BG}</color>'),
    ('<color name="element_background_dark">@color/palette_black_800</color>', f'<color name="element_background_dark">{NIGHT}</color>'),
])
# Text on gold buttons must be dark to stay readable
edit("library/ui-styles/src/main/res/values/theme_dark.xml", [
    ('<item name="colorOnPrimary">@android:color/white</item>', f'<item name="colorOnPrimary">{INDIGO}</item>'),
    ('<item name="colorOnSecondary">@android:color/white</item>', f'<item name="colorOnSecondary">{INDIGO}</item>'),
])
edit("vector-app/src/main/res/values/colors.xml", [
    ('<color name="launcher_background">#0DBD8B</color>', f'<color name="launcher_background">{INDIGO}</color>'),
])

# 3b. Voice messages: allow up to 4 hours (Element's default is 2 minutes).
# At Element's 24 kbps that is about 43 MB, just under the server's 50 MB upload limit.
edit("vector-config/src/main/java/im/vector/app/config/Config.kt", [
    ("const val VOICE_MESSAGE_LIMIT_MS = 120_000L", "const val VOICE_MESSAGE_LIMIT_MS = 14_400_000L"),
])

# 3c. Voice messages: playback speed button (1x / 1.5x / 2x) on every voice message.
copy(BR / "code" / "VoicePlaybackSpeed.kt", "vector/src/main/java/im/vector/app/features/voice/VoicePlaybackSpeed.kt")
helper = "vector/src/main/java/im/vector/app/features/home/room/detail/composer/AudioMessageHelper.kt"
edit(helper, [
    ("import android.media.MediaPlayer\n",
     "import android.media.MediaPlayer\nimport android.os.Build\n"),
    ("import im.vector.app.features.voice.VoiceFailure\n",
     "import im.vector.app.features.voice.VoiceFailure\nimport im.vector.app.features.voice.VoicePlaybackSpeed\n"),
    ("    private var playbackTicker: CountUpTimer? = null\n",
     "    private var playbackTicker: CountUpTimer? = null\n"
     "    private var appliedPlaybackSpeed = 1f\n\n"
     "    private fun applyPlaybackSpeed(player: MediaPlayer) {\n"
     "        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {\n"
     "            try {\n"
     "                player.playbackParams = player.playbackParams.setSpeed(VoicePlaybackSpeed.speed)\n"
     "                appliedPlaybackSpeed = VoicePlaybackSpeed.speed\n"
     "            } catch (failure: Throwable) {\n"
     "                Timber.w(failure, \"Unable to set voice playback speed\")\n"
     "            }\n"
     "        }\n"
     "    }\n"),
    ("                    prepare()\n                    start()\n                    seekTo(currentPlaybackTime)\n",
     "                    prepare()\n                    VoicePlaybackSpeed.load(context)\n                    applyPlaybackSpeed(this)\n                    start()\n                    seekTo(currentPlaybackTime)\n"),
    ("        if (mediaPlayer?.isPlaying.orFalse()) {\n            val currentPosition",
     "        if (mediaPlayer?.isPlaying.orFalse()) {\n            mediaPlayer?.let { if (appliedPlaybackSpeed != VoicePlaybackSpeed.speed) applyPlaybackSpeed(it) }\n            val currentPosition"),
])
edit("vector/src/main/res/layout/item_timeline_event_voice_stub.xml", [
    ('            tools:text="0:23" />\n',
     '            tools:text="0:23" />\n\n'
     '        <TextView\n'
     '            android:id="@+id/voicePlaybackSpeed"\n'
     '            style="@style/Widget.Vector.TextView.Body.Medium"\n'
     '            android:layout_width="wrap_content"\n'
     '            android:layout_height="wrap_content"\n'
     '            android:layout_marginStart="4dp"\n'
     '            android:background="?attr/selectableItemBackground"\n'
     '            android:contentDescription="Playback speed"\n'
     '            android:gravity="center"\n'
     '            android:minWidth="44dp"\n'
     '            android:minHeight="36dp"\n'
     '            android:paddingStart="6dp"\n'
     '            android:paddingEnd="6dp"\n'
     '            android:text="1x"\n'
     '            android:textColor="?vctr_content_secondary"\n'
     '            android:textStyle="bold"\n'
     '            app:layout_constraintBottom_toBottomOf="@id/voicePlaybackControlButton"\n'
     '            app:layout_constraintStart_toEndOf="@id/voicePlaybackTime"\n'
     '            app:layout_constraintTop_toTopOf="@id/voicePlaybackControlButton" />\n'),
    ('            app:layout_constraintStart_toEndOf="@id/voicePlaybackTime"\n            app:layout_constraintTop_toTopOf="parent" />',
     '            app:layout_constraintStart_toEndOf="@id/voicePlaybackSpeed"\n            app:layout_constraintTop_toTopOf="parent" />'),
])
item = "vector/src/main/java/im/vector/app/features/home/room/detail/timeline/item/MessageVoiceItem.kt"
edit(item, [
    ("import im.vector.app.features.voice.AudioWaveformView\n",
     "import im.vector.app.features.voice.AudioWaveformView\nimport im.vector.app.features.voice.VoicePlaybackSpeed\n"),
    ("        renderSendState(holder.voiceLayout, null)\n",
     "        renderSendState(holder.voiceLayout, null)\n"
     "        VoicePlaybackSpeed.load(holder.view.context)\n"
     "        holder.voicePlaybackSpeed.text = VoicePlaybackSpeed.label()\n"
     "        holder.voicePlaybackSpeed.setOnClickListener {\n"
     "            VoicePlaybackSpeed.cycle(it.context)\n"
     "            holder.voicePlaybackSpeed.text = VoicePlaybackSpeed.label()\n"
     "        }\n"),
    ("        holder.voicePlaybackTime.text = formatPlaybackTime(state.playbackTime)\n        holder.voicePlaybackWaveform.updateColors(state.percentage, playedColor, idleColor)\n    }\n\n    private fun renderPausedState",
     "        holder.voicePlaybackTime.text = formatPlaybackTime(state.playbackTime)\n        holder.voicePlaybackSpeed.text = VoicePlaybackSpeed.label()\n        holder.voicePlaybackWaveform.updateColors(state.percentage, playedColor, idleColor)\n    }\n\n    private fun renderPausedState"),
    ("        val voicePlaybackTime by bind<TextView>(R.id.voicePlaybackTime)\n",
     "        val voicePlaybackTime by bind<TextView>(R.id.voicePlaybackTime)\n        val voicePlaybackSpeed by bind<TextView>(R.id.voicePlaybackSpeed)\n"),
])

# 3d. Fix an Element bug that crashed recordings after a few minutes: the live waveform
# re-added the whole recording every 50 ms, so memory grew without limit. Draw only the
# newest bars instead (Element hid this with its 2 minute cap).
edit("vector/src/main/java/im/vector/app/features/home/room/detail/composer/voice/VoiceMessageViews.kt", [
    ("            amplitudeList.forEach {\n"
     "                (waveFormView as AudioWaveformView).add(AudioWaveformView.FFT(it.toFloat(), waveformColor))\n"
     "            }\n",
     "            val waveform = waveFormView as AudioWaveformView\n"
     "            waveform.clear()\n"
     "            amplitudeList.takeLast(400).forEach {\n"
     "                waveform.add(AudioWaveformView.FFT(it.toFloat(), waveformColor))\n"
     "            }\n"),
])
edit("vector/src/main/java/im/vector/app/features/home/room/detail/composer/voice/VoiceMessageRecorderView.kt", [
    ("voiceMessageViews.renderRecordingWaveform(state.amplitudeList.toList())",
     "voiceMessageViews.renderRecordingWaveform(state.amplitudeList.takeLast(400))"),
])

# 3e. Checklist button in the + menu: makes a shared list on Kingdom Lists and posts its link in the chat.
copy(BR / "code" / "KingdomLists.kt", "vector/src/main/java/im/vector/app/features/attachments/KingdomLists.kt")
copy(BR / "res" / "ic_attachment_kingdom_list.xml", "vector/src/main/res/drawable/ic_attachment_kingdom_list.xml")
edit("vector/src/main/res/layout/view_attachment_type_selector.xml", [
    ('            android:orientation="horizontal">\n\n',
     '            android:orientation="horizontal">\n\n'
     '            <ImageButton\n'
     '                android:id="@+id/attachmentKingdomListButton"\n'
     '                android:layout_width="@dimen/layout_touch_size"\n'
     '                android:layout_height="@dimen/layout_touch_size"\n'
     '                android:layout_marginEnd="2dp"\n'
     '                android:background="?android:attr/selectableItemBackground"\n'
     '                android:contentDescription="Checklist"\n'
     '                android:src="@drawable/ic_attachment_kingdom_list"\n'
     '                app:tint="?colorPrimary" />\n\n'),
])
edit("vector/src/main/java/im/vector/app/features/attachments/AttachmentTypeSelectorView.kt", [
    ("        fun onTypeSelected(type: AttachmentType)\n    }\n",
     "        fun onTypeSelected(type: AttachmentType)\n        fun onKingdomListSelected() {}\n    }\n"),
    ("        views.attachmentVoiceBroadcast.configure(AttachmentType.VOICE_BROADCAST)\n",
     "        views.attachmentVoiceBroadcast.configure(AttachmentType.VOICE_BROADCAST)\n"
     "        TooltipCompat.setTooltipText(views.attachmentKingdomListButton, \"Checklist\")\n"
     "        views.attachmentKingdomListButton.setOnClickListener {\n"
     "            dismiss()\n"
     "            callback?.onKingdomListSelected()\n"
     "        }\n"),
])
edit("vector/src/main/java/im/vector/app/features/home/room/detail/composer/MessageComposerFragment.kt", [
    ("import im.vector.app.features.attachments.ContactAttachment\n",
     "import im.vector.app.features.attachments.ContactAttachment\nimport im.vector.app.features.attachments.KingdomLists\n"),
    ("    override fun onTypeSelected(type: AttachmentType) {\n",
     "    override fun onKingdomListSelected() {\n"
     "        KingdomLists.showCreateDialog(this, session, roomId)\n"
     "    }\n\n"
     "    override fun onTypeSelected(type: AttachmentType) {\n"),
])

# 3f. Lists button at the top of every chat: every list shared in that chat, pinned ones first.
copy(BR / "res" / "ic_kingdom_star_filled.xml", "vector/src/main/res/drawable/ic_kingdom_star_filled.xml")
copy(BR / "res" / "ic_kingdom_star_outline.xml", "vector/src/main/res/drawable/ic_kingdom_star_outline.xml")
edit("vector/src/main/res/menu/menu_timeline.xml", [
    ('    tools:ignore="AlwaysShowAction">\n',
     '    tools:ignore="AlwaysShowAction">\n\n'
     '    <item\n'
     '        android:id="@+id/kingdom_lists"\n'
     '        android:icon="@drawable/ic_attachment_kingdom_list"\n'
     '        android:title="Lists"\n'
     '        app:iconTint="?colorPrimary"\n'
     '        app:showAsAction="always" />\n'),
])
edit("vector/src/main/java/im/vector/app/features/home/room/detail/TimelineViewModel.kt", [
    ("                    R.id.open_matrix_apps -> true\n",
     "                    R.id.open_matrix_apps -> true\n"
     "                    R.id.kingdom_lists -> true\n"),
])
edit("vector/src/main/java/im/vector/app/features/home/room/detail/TimelineFragment.kt", [
    ("import im.vector.app.features.attachments.ShareIntentHandler\n",
     "import im.vector.app.features.attachments.ShareIntentHandler\nimport im.vector.app.features.attachments.KingdomLists\n"),
    ("            R.id.search -> {\n",
     "            R.id.kingdom_lists -> {\n"
     "                KingdomLists.showRoomLists(this, session, timelineArgs.roomId)\n"
     "                true\n"
     "            }\n"
     "            R.id.search -> {\n"),
])

# 4. Logos and icons
res = BR / "res"
copy(res / "element_logo_green.xml", "library/ui-styles/src/main/res/drawable/element_logo_green.xml")
copy(res / "element_logotype.xml", "vector/src/main/res/drawable/element_logotype.xml")
copy(res / "ic_launcher_foreground.xml", "vector-app/src/main/res/drawable-anydpi-v26/ic_launcher_foreground.xml")
for d in ["mdpi", "hdpi", "xhdpi", "xxhdpi", "xxxhdpi"]:
    copy(BR / "icons" / f"mipmap-{d}" / "ic_launcher.png", f"vector-app/src/main/res/mipmap-{d}/ic_launcher.png")
    copy(BR / "icons" / f"mipmap-{d}" / "ic_launcher_round.png", f"vector-app/src/main/res/mipmap-{d}/ic_launcher_round.png")
    copy(BR / "icons" / f"drawable-{d}" / "ic_stat_kingdom_chat.png", f"vector/src/main/res/drawable-{d}/ic_notification.png")

# 5. Welcome screen words
strings = "library/ui-strings/src/main/res/values/strings.xml"
words = {
    "login_splash_title": "Welcome to Kingdom Chat",
    "ftue_auth_carousel_secure_title": "Fellowship, kept private.",
    "ftue_auth_carousel_secure_body": "Chat with your Kingdom Life family one on one or in groups, on a server run by the ministry.",
    "ftue_auth_carousel_control_title": "No ads. No data mining.",
    "ftue_auth_carousel_control_body": "Kingdom Chat runs on our own server. Your messages are never sold or used for advertising.",
    "ftue_auth_carousel_encrypted_title": "End to end encrypted.",
    "ftue_auth_carousel_encrypted_body": "Only you and the people in your chat can read your messages. Not even the server can.",
    "ftue_auth_carousel_workplace_title": "Stay connected all week.",
    "ftue_auth_carousel_workplace_body": "Prayer requests, Midrash updates and encouragement, all in one place.",
}
for k, v in words.items():
    set_string(strings, k, v)
print(f"  edited {strings}")

# 6. Firebase (notifications)
gs = BR / "google-services.json"
if not gs.exists():
    fail("branding/google-services.json is missing. Download it from Firebase and upload it to the branding folder.")
try:
    data = json.loads(gs.read_text())
except Exception:
    fail("branding/google-services.json is not valid JSON")
pkgs = [c.get("client_info", {}).get("android_client_info", {}).get("package_name") for c in data.get("client", [])]
if APP_ID not in pkgs:
    fail(f"google-services.json is for {pkgs}, but the app is {APP_ID}. In Firebase, add an Android app with package name {APP_ID}.")
copy(gs, "vector-app/src/gplay/release/google-services.json")

print("Kingdom Chat branding applied.")
