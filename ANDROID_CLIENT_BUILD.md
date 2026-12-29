# KanyeGram Android client build

The Android application is built from the public `iamxvbaba/gramsrv-telegram` source at commit
`ac170f3b221f8520573e3edd3965a80512245447`, with a build-time patch for the selected
KanyeGram server's public MTProto address and RSA key.

- Upstream: https://github.com/iamxvbaba/gramsrv-telegram
- License: GNU GPL-2.0-or-later (see upstream LICENSE).
- This repository contains the build/patch scripts; the upstream source is cloned by GitHub Actions.
- The current workflow creates an ARM64 debug/test APK. It is not a production-signed release.
- The server's public descriptor is fetched from `/owpengram/server-info` on the MTProto port.
- The app name and Android application ID are rebranded to KanyeGram. Existing upstream Telegram-derived UI text and artwork may still remain and require further rebranding.
