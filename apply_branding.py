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
