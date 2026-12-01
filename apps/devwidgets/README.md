# DevWidgets

Version **3.0**, English interface, near-black / gray / white palette.
Project directory: `apps/devwidgets/`.
Install **[dist/DevWidgets-3.0.apk](dist/DevWidgets-3.0.apk)** over the previous app. The Android package ID and signing key are preserved, so this is an update rather than a separate installation. Existing data is retained until you change your profile. Internal package names and the old certificate name remain unchanged for update compatibility.

## Your GitHub and server

Open **GitHub and server settings**, enter your GitHub username, server hostname or IP, and TCP port, then tap **Save and refresh**. These settings apply to all data widgets. IPv4, IPv6 and DNS names are supported. Enter a hostname without `https://`, a path or an embedded port. No account password, GitHub token or SSH key is needed.

Fresh installations start with empty GitHub/server fields and make no data requests until configured. Leave either field blank to disable its check. The contribution grid and profile link use the selected username; the status widget displays the selected endpoint. Tap **Set up GitHub**, an unconfigured small grid or the server address to open settings; settings are also always available from the app.

Changing settings starts a new cache and refreshes the widgets. A request from the previous profile cannot publish its results into the new cache. Upgrades from older APKs with existing data retain the previous author's profile until changed, so installed widgets continue working. Dev / Life does not depend on these settings.

## Widgets

Sizes below are **width × height** in launcher cells.

| Widget | Size | Contents |
| --- | --- | --- |
| GitHub + Server | 4 × 2 | 26-week contribution calendar, TCP availability, timestamps and refresh |
| Contributions | 2 × 1 | Only the activity grid: 13 weeks, 7 days per week |
| Dev / Life | 2 × 1 | Two buttons: `</>` Dev and a person icon for Life |

The new small widgets are one row high and two columns wide. The app provides an individual preview and Add button for each widget. You can also add them through the launcher's **Widgets → DevWidgets** list.

Contribution calendars use **your configured GitHub username**. Brighter squares mean more contributions; outlines mean data is unavailable. The small grid dims after a failed update and exposes the cached timestamp in its accessibility description. Tap the configured small grid to refresh. The larger calendar opens your GitHub profile.

## Dev / Life setup

1. Install the update and open **DevWidgets**.
2. Tap **Allow Do Not Disturb access** and grant access to **DevWidgets** in Android settings.
3. Return and add the **Dev / Life** widget.
4. Tap **Dev** or **Life**. Granting access by itself does not mute your phone.

**Dev** creates/activates the app's own Android Do Not Disturb rule, disallows sound categories and hides intercepted notification effects. It also selects silent ringing and sets media, alarm, system, ring and notification volumes to zero. **Alarms are silenced too.** The current levels are saved before muting. Repeated Dev taps do not replace that snapshot with zeros.

**Life** deactivates DevWidgets' rule, enables normal ringing and restores saved sound levels. Previously silent or unknown streams use a modest 25% volume (at least one step). If no Dev snapshot exists, current nonzero levels are retained. The snapshot is kept when a restore operation fails so Life can be retried.

On Android 10+, the app only changes its own rule. Another active Android mode can still suppress notifications after Life; the app checks after the asynchronous system change and opens Modes settings if necessary. The widget highlights Dev based on the actual rule state on Android 15+, and highlights Life only when DND is off and ringing is normal. On Android 8–9, mode switching uses the older global DND API.

An ordinary Android app cannot guarantee suppression of emergency alerts, in-call audio, protected system behavior or DND-bypass exceptions. Notifications are intercepted/hidden by DND, not permanently deleted or disabled per app. If you change or revoke system access, Android controls what remains permitted. To remove DevWidgets, switch to Life first to restore the sound levels it changed.

Mode buttons work locally and need no GitHub/server connectivity. They do not need notification-reading or accessibility-service access. Permissions added in this version are `ACCESS_NOTIFICATION_POLICY` (manually approved in Settings) and `MODIFY_AUDIO_SETTINGS`.

References: [Android notification policy and rule ownership](https://developer.android.com/reference/android/app/NotificationManager), [ZenPolicy sound and visual effects](https://developer.android.com/reference/android/service/notification/ZenPolicy.Builder), [widget sizing](https://developer.android.com/develop/ui/views/appwidgets/layouts).

## Calendar and server behavior

The public calendar is fetched without a token from `https://github.com/users/<username>/contributions`. The parser reads dates and activity levels from HTML; GitHub markup changes can require an update. ETag caching and HTTP 403/429 retry delays are supported. Contributions include more than commits; see [GitHub's description](https://docs.github.com/en/account-and-profile/concepts/contributions-on-your-profile).

Calendar refresh is approximately every 30 minutes while either data widget is installed. Android can delay background work to save battery. Manual requests have a 15-second cooldown. Removing one data widget keeps updates running for the other; removing both cancels recurring data work. The mode widget does not schedule network updates.

Server checks open a TCP connection to **your configured host and port** without login or application data. An open port does not guarantee service health. Timestamps describe the last check rather than continuous monitoring. The app preview may request a data refresh when opened.

No ads, analytics or intermediary server. Network connections go only to GitHub and the configured server. Calendar and sound snapshots are stored in private application preferences.

## Build and source

Requires Linux x86_64, Python 3.10+, JDK 17+, Android SDK Platform 35 and Build Tools 35.0.0. The builder can discover JDKs installed by JetBrains Toolbox. Missing SDK tools are downloaded from Google's official repository and checked against its published checksum and size metadata.

```sh
python3 build.py
# With the SDK already cached:
python3 build.py --offline
# Pure Java tests, no device or network required:
python3 tests/run.py
```

Build output: `dist/DevWidgets-3.0.apk`. Source archive: `dist/DevWidgets-source.zip`. Checksums: `dist/SHA256SUMS`. Keep the private `signing/` directory for future compatible updates; it is excluded from the source archive. Android 8+; target API 35. No Gradle or third-party libraries required.

## Validation and device check

Checked: Java/resource compilation, DEX packaging, APK alignment and signature, compatibility with the previous signing certificate, English UI strings and all three widget providers/sizes. Tests cover calendar dates/cache, 13-week alignment, repeated Dev/Life, permission denial, snapshot storage failure, recovery after partially failed mute/restore, volume limits, username/hostname/port validation, fresh settings, legacy migration and cache isolation when switching profiles (including failed cleanup and late writes).

The new APK has **not been executed on a Pixel or emulator** here. Pure Java tests exercise the switching sequence with a fake device; they cannot prove Android's sound/DND behavior. On your Pixel, check Dev with a test notification/media playback, then Life, and try Life while a separate system mode is active. Live GitHub/server access was not verified from this sandbox.
