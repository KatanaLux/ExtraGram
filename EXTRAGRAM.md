# ExtraGram (fork of Telegram-Android, GPLv2)

All connections to Telegram infrastructure are removed from the networking core.

## What was changed
- `TMessagesProj/jni/tgnet/extragram_config.h` - the ONLY place with server address / port / RSA key.
- `ConnectionsManager.cpp` - hardcoded Telegram DC IPs (149.154.*, 91.108.*, 95.161.*, 2001:b28/67c) removed; one custom DC.
- `ConnectionsManager.java` - DoH/TXT config lookups (dns.google.com, Cloudflare, apv3.stel.com) disabled; hostname resolve uses system DNS.
- `MessagesController.java` - stel.com domains removed.
- `BuildVars.java` - APP_ID / APP_HASH emptied (set your own).
- App name -> ExtraGram, applicationId -> `com.extragram.messenger`.

## To make it actually work you need
1. A MTProto-compatible backend (e.g. self-hosted Teamgram / own implementation).
2. In `extragram_config.h`: set `EG_DC_IPV4`, `EG_DC_PORT`, and replace `EG_SERVER_PUBLIC_KEY` with your server's RSA public key.
3. In `BuildVars.java`: set `APP_ID` and `APP_HASH` from your backend.
4. Push notifications: add your own `google-services.json` (or remove Firebase), otherwise FCM will not work.
5. Build: Android Studio + NDK (see upstream README), variant `TMessagesProj_App`.

## Not touched (still point to telegram.org, only open in browser when user taps)
Help/FAQ/Terms links, t.me link parsing, Google Play services (maps, billing, ML Kit). Remove/replace if you need a fully offline-from-Google build.

## License
GPLv2: you must publish your modified source and keep the license/copyright notices.

## CI (GitHub Actions)
`.github/workflows/build-apk.yml` builds a release APK on every push to `main` (Actions tab -> run -> Artifacts -> ExtraGram-apk).
Manual run lets you pick ABI (arm64-v8a is fastest).
Optional repo secrets: `KEYSTORE_BASE64`, `KEYSTORE_PASSWORD`, `KEY_ALIAS`, `KEY_PASSWORD` (own signing key), `GOOGLE_SERVICES_JSON` (own Firebase for push).
The `google-services.json` files in the repo are STUBS (upstream Telegram Firebase config was removed). Push notifications need your own Firebase project.
Without own keystore the APK is signed with the public upstream test key - do NOT distribute such builds.
