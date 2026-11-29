# Monochrome Status — Pixel / Android widget

Version **1.2** uses a compact **4 × 2** layout and an English interface.
Install `dist/Monochrome-Status-1.2.apk` over the previous version. The signing key is unchanged.
Existing home-screen widgets can retain their old size: resize to two rows, or remove and add the widget again.

## Widget

- A 26-week GitHub activity calendar for **ra1zzzengpt**, with five shades of gray.
- TCP availability and connection latency for **109.230.160.49:2222**, in one row.
- Separate GitHub (GH) and server (TCP) update timestamps.
- Manual refresh and a link to the GitHub profile.

One square represents one day. Lighter squares mean more contributions; outlines mean missing data. Future days are hidden. The calendar includes the activity counted by GitHub, not just commits. See [GitHub contributions](https://docs.github.com/en/account-and-profile/concepts/contributions-on-your-profile).

The calendar scales to the available space while keeping squares proportional. The extra title and color legend have been removed to save height. Default launcher dimensions are four columns by two rows; minimum resize height is 110 dp. The app preview is 156 dp high. Actual cell dimensions depend on the launcher and display settings.

The palette remains near-black, gray and white: `#181818`, `#303030`, `#E0E0E0`. Android 8+; target API 35. There are no third-party dependencies or native components.

## Install

1. Transfer the APK to your phone and open it. Allow installation from your chosen app if Android asks.
2. Open **Monochrome Status** and tap **Add 4 × 2 widget**.
3. Alternatively, long-press the home screen → **Widgets → Monochrome Status**.
4. Tap ↻ to refresh. Network access is required for the first calendar download.

## Refresh and data

Background updates run approximately every 30 minutes. Android can delay them to save battery. Manual refresh requests are limited to one per 15 seconds. The widget shows the latest stored results and timestamps, not a continuous live monitor.

Server checks only open a TCP connection. No password, login or application data is sent. An open port does not guarantee service health. Failed connections display **Unreachable**; absence of a network displays **No network**.

The public calendar is fetched without a token from `https://github.com/users/ra1zzzengpt/contributions`. Dates and activity levels are read from the HTML. This is not a stable API: GitHub markup changes may require a parser update. ETag caching and retry delays for HTTP 403/429 are supported. Failed updates retain the last calendar with a **GH cached** label. Before the first successful load, the widget displays **Activity not loaded yet**.

Connections go only to github.com and the configured TCP endpoint. No ads, analytics or intermediary server. Cached results are stored in the app's private preferences.

## Build

Requires Linux x86_64, Python 3.10+ and JDK 17+. The script also discovers JDKs installed through JetBrains Toolbox.

```sh
python3 build.py
```

Uses Android SDK Platform 35 and Build Tools 35.0.0 from `ANDROID_HOME`, `ANDROID_SDK_ROOT` or `.toolchain/`. Missing tools are downloaded from Google's official SDK server and checked against published size/checksum metadata. Android Studio and Gradle are not required.

With the SDK already installed:

```sh
python3 build.py --offline
```

Outputs: `dist/Monochrome-Status-1.2.apk` and `dist/SHA256SUMS`.
Keep the existing `signing/` directory: future APK updates must use the same key. Signing keys and passwords are excluded from the source ZIP.

## Validation

Android resources and Java compilation, DEX generation, APK alignment and signature verification are checked during the build. The source tree has been checked for untranslated Russian UI text and widget sizing metadata.

Calendar parser fixture tests can be run with:

```sh
python3 tests/run.py
```

These cover dates, activity levels, leap days, cache handling, invalid HTML and week boundaries. They do not verify live GitHub markup.

The new layout has not been run on a Pixel or emulator in this environment. Live GitHub loading and server availability have not been verified here; github.com DNS was unavailable in the development sandbox.

Sources: [Android widget sizing](https://developer.android.com/develop/ui/views/appwidgets/layouts), [JobScheduler](https://developer.android.com/reference/android/app/job/JobScheduler).
