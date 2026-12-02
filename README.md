# Kingdom Chat for Android

Kingdom Chat is the private, end-to-end encrypted chat app of Kingdom Life Ministry.
It connects to `chat.kingdom-life-ministry.com`.

**Download the app:** [KingdomChat.apk (latest)](../../releases/latest/download/KingdomChat.apk)

## How this is built

Kingdom Chat is [Element Classic](https://github.com/element-hq/element-android)
(AGPL-3.0) with Kingdom Chat branding applied on top. This repository holds only the
branding and the build recipe; the app's source is Element's, at the version in
`ELEMENT_VERSION`.

- `apply_branding.py` changes the app name and id, the server, the notification
  service, the colors, the logos and the welcome screen words.
- `branding/` holds the logos, icons and the Firebase file for notifications.
- `.github/workflows/build.yml` downloads Element, applies the branding, builds,
  signs and publishes the APK as a release.

To build: **Actions > Build Kingdom Chat APK > Run workflow**. A new build also runs
automatically when anything in `branding/`, `apply_branding.py` or `ELEMENT_VERSION`
changes.

To update to a newer Element version: change `ELEMENT_VERSION` to the new tag
(see Element's releases), save, and the build runs.

## License

Kingdom Chat is distributed under the GNU Affero General Public License v3, the same
license as Element Classic (see `LICENSE`). The complete source of every build is
Element's source at the tag in `ELEMENT_VERSION` plus the changes in this repository.
