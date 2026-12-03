# DevWidgets

Version **4.4**, English interface, neutral Material You inspired surfaces, rounded shapes and gray / white accents across all five widgets.
Project directory: `apps/devwidgets/`.

Install **[dist/DevWidgets-4.4-standalone.apk](dist/DevWidgets-4.4-standalone.apk)**. This build uses package `local.monochrome.devwidgets` and the same signing key as standalone 4.0, so it updates standalone 4.0 / 4.1 / 4.2 / 4.3 in place and installs alongside version 3.0. Photos, settings and widget placements from standalone 4.0 / 4.1 / 4.2 / 4.3 are retained. Data and widget placements from the separate 3.0 app are not migrated. The original 3.0 APK is retained in `dist/`.

## Photos

Open **Choose photos & customize** to pick multiple images through Android's document picker. Only selected images are accessed; no broad gallery permission is requested. Copies are stored privately, so deleting or moving a gallery original does not break the widget. Each image may be up to 100 MB. Unsupported or unavailable selections are reported; successfully imported images are retained. GIF/animated images display as stills.

- **Add Photos** pins a resizable widget, starting at 2 × 2 cells. The launcher widget list also works. An empty widget opens photo setup.
- **Rounded, Circle, Arch, Pebble, Flower, Soft star, Bloom, Scallop, Clover** shape masks have a live preview and center-crop the widget image. Circular shapes keep their proportions when resized.
- **Black & white widget** applies to the rendered widget only. Originals, exports and the full-screen viewer remain in color.
- Set the interval in minutes: **0** means manual; **15–10080** minutes enables automatic rotation. A 15-minute periodic Android job checks whether a change is due. This is approximate: non-multiple intervals round up to a later job, and Doze/battery saving can delay it further. No exact alarm or battery exemption is requested.
- **Invisible touch zones** cover the full widget height: the left 25% goes to the previous photo, the middle 50% opens the displayed photo, and the right 25% goes to the next photo. No arrows, shadows, button backgrounds or settings icon are drawn. Navigation restarts that widget's interval. All three zones retain accessibility labels and keyboard focus. The in-app widget preview uses the same zones. An empty album opens setup; if a photo cannot be decoded, the center opens album management and the edges still let you skip it. The dedicated full-screen photo viewer retains horizontal swipes and accessible navigation buttons.
- **Save all originals as ZIP** writes the complete album to a location selected in Android's document picker. Photos retain their original bytes; archive names are generated unique names. A failed export may leave a partial destination file: retry and replace it. The source photos remain intact.
- Album thumbnails let you inspect and remove private copies, with confirmation. Removal never deletes gallery originals. The album is paginated in groups of 20.

All Photos instances share **one album, shape, monochrome setting and interval**, with independent current positions. Local photos never go to GitHub or the configured server. Private copies are removed when the app is uninstalled or its data is cleared; export before doing so. Keep the app open while importing or exporting; interrupted operations may need to be retried.

**Pixel Launcher limitation:** ordinary Android widgets cannot intercept horizontal home-screen swipes; those navigate launcher pages. Home-screen navigation here uses invisible edge tap zones; horizontal swipes work in the photo viewer. See [Android widget gesture restrictions](https://developer.android.com/develop/ui/views/appwidgets/overview#limitations). This app does not replace the launcher or use accessibility overlays.

## Your GitHub and server

Open **GitHub and server settings**, enter your GitHub username, server hostname or IP, and TCP port, then tap **Save and refresh**. These settings apply to all data widgets. IPv4, IPv6 and DNS names are supported. Enter a hostname without `https://`, a path or an embedded port. No account password, GitHub token or SSH key is needed.

Fresh installations start with empty GitHub/server fields and make no data requests until configured. Leave either field blank to disable its check. The contribution grid and profile link use the selected username; the status widget displays the selected endpoint. Tap **Set up GitHub**, an unconfigured small grid or the server address to open settings; settings are also always available from the app.

Changing settings starts a new cache and refreshes the widgets. A request from the previous profile cannot publish its results into the new cache. Upgrades from older APKs with existing data retain the previous author's profile until changed, so installed widgets continue working. Code / Life does not depend on these settings.

## Widgets

Sizes below are **width × height** in launcher cells.

| Widget | Size | Contents |
| --- | --- | --- |
| GitHub + Server | 4 × 2 | 26-week contribution calendar, TCP availability, timestamps and refresh |
| Contributions | 2 × 1 | Dense activity grid: 26 weeks (up to 182 days), 7 days per week |
| Code / Life | 2 × 1 | Notification suppression on/off, without changing audio volumes |
| GitHub streak | 1 × 1 | Consecutive contribution days, with current/cached/unknown states |
| Photos | 2 × 2 and larger | Selected photos, nine shapes, monochrome and invisible edge navigation |

Contributions and Code / Life are one row high and two columns wide. GitHub streak occupies one cell (1 × 1), with a centered auto-sized number and a short caption. The app provides an individual preview and Add button for each widget. You can also add them through the launcher's **Widgets → DevWidgets** list.

Contribution calendars use **your configured GitHub username**. Brighter squares mean more contributions; outlines mean data is unavailable. The small grid dims after a failed update and exposes the cached timestamp in its accessibility description. Tap the configured small grid to refresh. The larger calendar opens your GitHub profile.

## Shapes for every widget

Open **Widget shapes** in the app to choose **Rounded, Capsule, Arch, Pebble, Soft star, Bloom, Scallop, Clover or Flower** independently for GitHub + Server, Contributions, GitHub streak and Code / Life. The visual shape gallery and live previews show each contour. New clock-inspired options include a soft five-point star, six-petal bloom, twelve-wave scallop and four-lobed clover. Photo masks keep their proportions; wide data widgets use flatter lobes and safe insets so text remains inside the contour. Settings apply to every installed instance of that widget type; backgrounds and safe content insets adapt when resized. No shape/settings buttons are added to the home screen. Photos retain their nine image masks in **Choose photos & customize**.

## GitHub streak

Add **GitHub streak** from the app or the launcher widget list. Its default and minimum size is **1 × 1**; larger sizes remain available. Existing placements may retain their old launcher span after an update: resize the widget to one cell or remove and add it again. All nine surface shapes and in-app previews support the compact tile. It shares the configured GitHub username, cache and refresh schedule. Tap it to refresh, or to set up GitHub on a fresh install.

Streak means consecutive calendar days with any GitHub contribution activity (not just commits). If today's activity is zero, the run ending yesterday remains current until the day ends. Dates use the phone's local calendar date against GitHub's dated cells. A missing current day displays **—**, not a fabricated zero. Missing history behind an otherwise known run displays **N+** (at least N days). This also handles streaks that extend beyond the fetched calendar. Failed refreshes label known results **cached**; the accessibility description includes the cache time. GitHub reporting/time-zone delays can delay new activity.

## Code / Life setup

1. Open DevWidgets and tap **Allow Do Not Disturb access**.
2. Grant policy access in Android Settings, return and add **Code / Life**.
3. Tap **Code** to suppress notification interruptions, or **Life** to stop suppression.

**Code** configures the app's DND rule to suppress notification sounds, vibrations and visual effects. It explicitly allows media, games/navigation, alarms, system sounds and calls. **Neither button writes volume levels or changes the ringer mode.** The app no longer requests `MODIFY_AUDIO_SETTINGS`. Life deactivates only this app's rule on Android 10+; other system/app modes can still suppress notifications or audio.

On upgrade from 4.0, the existing rule's mute-all policy is replaced without activating a disabled rule. If 4.0 already set the phone's volume sliders to zero or selected silent ringing, restore them once using Android's volume/ringer controls: 4.1 deliberately does not write those settings. Historical volume snapshots are not applied by Code/Life.

Android 8–9 only expose a global DND policy. The app saves the previous notification policy/filter before Code and restores them on Life; repeated Code taps preserve the original snapshot. On those versions, switch back to Life before uninstalling. Modern Pixels use the app-owned rule instead.

DND suppresses interruptions; it does not delete notifications. Emergency alerts and DND-bypass exceptions remain controlled by Android. Granting access alone does not activate Code. No notification-reading or accessibility-service permission is needed.

References: [Android notification policy and rule ownership](https://developer.android.com/reference/android/app/NotificationManager), [ZenPolicy category and visual controls](https://developer.android.com/reference/android/service/notification/ZenPolicy.Builder).

## Calendar and server behavior

The public calendar is fetched without a token from `https://github.com/users/<username>/contributions`. The parser reads dates and activity levels from HTML; GitHub markup changes can require an update. ETag caching and HTTP 403/429 retry delays are supported. Contributions include more than commits; see [GitHub's description](https://docs.github.com/en/account-and-profile/concepts/contributions-on-your-profile).

Calendar refresh is approximately every 30 minutes while any data widget is installed. Android can delay background work to save battery. Manual requests have a 15-second cooldown. Removing one data widget keeps updates running for any remaining GitHub/server/streak widgets; removing all three types cancels recurring data work. The mode widget does not schedule network updates.

Server checks open a TCP connection to **your configured host and port** without login or application data. An open port does not guarantee service health. Timestamps describe the last check rather than continuous monitoring. The app preview may request a data refresh when opened.

No ads, analytics or intermediary server. Network connections go only to GitHub and the configured server. Calendar and sound snapshots are stored in private application preferences.

## Build and source

Requires Linux x86_64, Python 3.10+, JDK 17+, Android SDK Platform 35 / 36 and matching Build Tools 35.0.0 / 36.0.0. The builder can discover JDKs installed by JetBrains Toolbox. Missing SDK tools are downloaded from Google's official repository and checked against its published checksum and size metadata.

```sh
# Separate app, new local signing key (preserve signing/ for subsequent updates):
python3 build.py --standalone
# Using an existing SDK 36 installation, without network:
python3 build.py --offline --compile-sdk 36 --build-tools 36.0.0 --standalone
# Original app identity: requires the original signing/release.p12 and password.txt:
python3 build.py --offline
# Pure Java tests, no device or network required:
python3 tests/run.py
```

Build output: `dist/DevWidgets-4.4-standalone.apk` (separate app) or `dist/DevWidgets-4.4.apk` (original identity). The builder refuses to silently replace a missing original release key. Source archive: `dist/DevWidgets-source.zip`. Checksums: `dist/SHA256SUMS`. Keep the private `signing/` directory for future compatible updates; it is excluded from the source archive. Android 8+; target API 35. No Gradle or third-party libraries required.

## Validation and device check

Checked: Java/resource compilation, DEX packaging, APK alignment and signature, compatibility with the previous signing certificate, English UI strings and all five widget providers/sizes. Tests cover calendar dates/cache, 13/26-week alignment, notification-only Code/Life, permission denial, repeated taps, rule migration, legacy notification policy restoration, username/hostname/port validation, fresh settings, legacy migration and cache isolation when switching profiles (including failed cleanup and late writes).

Photo tests additionally cover rotation wraparound, manual/automatic timing, invalid import cleanup, independent private copies, path lookup confinement, and byte-identical ZIP export using JVM I/O fixtures. Android image decoding, shape rendering, picker interactions and launcher behavior require device checks.

Tests also cover streak grace for today, leap/year boundaries, incomplete history and stale current dates. The actual notification controller is compiled against test Android services (without an AudioManager API) and checked for category permissions, repeated taps, denied access, migration retries and legacy policy restoration. These fixtures cannot prove Android or Pixel behavior.

The new APK has **not been executed on a Pixel or emulator** here. Pure Java tests exercise the notification controller with fake Android services; they cannot prove Android's actual DND behavior. On your Pixel, check Code with a test notification while music is playing, then Life, and try Life while a separate system mode is active. Live GitHub/server access was not verified from this sandbox.


### Photos device acceptance checks

1. Install the standalone APK alongside 3.0; add Photos from the new app or launcher. Add JPEG, PNG and an EXIF-rotated portrait; cancel a picker once and confirm no change.
2. Resize the widget in portrait and landscape, try all nine shapes and monochrome. Check the preview and home-screen image, including a one-photo and empty album.
3. Tap both invisible edge zones, then the center: the displayed photo should open directly. Swipe both ways in the viewer. Rotate the phone during import and preview; return to settings.
4. Export to ZIP and compare originals; remove an album copy and verify the gallery original remains. Try an unavailable document and an interrupted export.
5. Set 15 minutes, then manual, reboot and check rotation with the expected Android scheduling delay. Add two photo widgets, remove one, then both; the other widgets must keep working.
6. Check the gray rounded surfaces of Contributions, GitHub + Server and Code / Life, including all nine shape choices, active modes and refreshing contributions.

### 4.1 device checks

- Update standalone 4.0 with 4.1, retaining photos and widget placements. Confirm that the photo has no gear or button background, with invisible full-height edge navigation and a central photo-opening zone.
- Try all nine neutral shapes for every non-photo widget at its minimum and enlarged sizes; inspect text and controls near curved edges.
- Add streak as the only data widget, refresh it, change username, then remove it; confirm scheduled data work follows widget presence.
- With media playing, note all volume sliders and ringer mode, tap Code, send a test notification, then tap Life. Music/alarm/call categories must remain allowed and sliders/ringer mode unchanged. Also test with another Android DND mode active.

### 4.2 device checks

Update standalone 4.0 / 4.1 with 4.2. Check taps in the upper, middle and lower parts of the left/right quarters and the center half. Confirm no arrows, shadows, controls or gear are visible on any photo shape, before and after resizing. Check an empty album, a one-photo album and TalkBack labels. Horizontal gestures on the home screen still belong to the launcher.

### 4.3 device checks

Add GitHub streak at 1 × 1 and try Rounded, Capsule, Arch and Pebble. Check 0, 1, three-digit counts, N+, cached, no-data and unconfigured states; the short visible caption is complemented by the full accessibility description. Resize an existing 2 × 1 streak to 1 × 1, or re-add it if the launcher retains its old span.

## Automatic GitHub releases

[The release workflow](../../.github/workflows/devwidgets-release.yml) runs on **every pushed tag**, including tags with slashes. It runs the Java and release-automation tests, builds a fresh standalone APK, verifies its signature/alignment, creates a draft release with GitHub-generated notes plus a commit list, uploads the APK, source ZIP and `SHA256SUMS`, then publishes it. Failed uploads leave a draft rather than an incomplete public release. Reruns can resume a draft; an already published release is never overwritten.

One-time setup: in the repository's **Settings → Secrets and variables → Actions**, create:

| Secret | Value |
| --- | --- |
| `DEVWIDGETS_KEYSTORE_BASE64` | Base64 of the existing `apps/devwidgets/signing/standalone/release.p12` |
| `DEVWIDGETS_KEYSTORE_PASSWORD` | Contents of `apps/devwidgets/signing/standalone/password.txt` |

Using an authenticated GitHub CLI from the repository root (these commands pipe secrets directly, without printing them):

```sh
base64 -w0 apps/devwidgets/signing/standalone/release.p12 | gh secret set DEVWIDGETS_KEYSTORE_BASE64 --repo ra1zzzengpt/Homelet
gh secret set DEVWIDGETS_KEYSTORE_PASSWORD --repo ra1zzzengpt/Homelet < apps/devwidgets/signing/standalone/password.txt
```

Keep this exact key to preserve compatibility with the standalone APKs already installed. CI refuses to generate a replacement key, stores the restored signing material only in runner temporary storage, and removes it in an `always()` cleanup step. Only the newly built APK, source ZIP and checksums are uploaded; signing files are never release assets.

Commit and push the workflow and app changes first, then push a tag, for example:

```sh
git tag v4.4.0
git push origin v4.4.0
```

The APK version name comes from the tag (`v4.4.0` → `4.4.0`); other tag names are converted to safe filenames. Android's version code is `1000 + GITHUB_RUN_NUMBER`, so subsequent workflow runs are installable updates independent of tag spelling. Rerunning the same workflow run preserves its version code. Keep this workflow's run counter continuous; after installing CI builds, local builds also need a higher `--version-code` to upgrade them.

Release source archives contain `BUILD-INFO.json` with the effective version and SDK arguments; tagged builds do not modify the source manifest. Use its values with `build.py --version-name ... --version-code ... --standalone` to reproduce that version. `--output-dir` lets CI isolate fresh artifacts from older APKs checked into `dist/`.

No release has been published by this local change. The workflow takes effect after it and the required app sources are committed/pushed and the two repository secrets are configured. GitHub's generated notes behavior is documented in [the release CLI](https://cli.github.com/manual/gh_release_create).
