# KanyeGram Android client build

KanyeGram's Android client is built from the official OpenGram Android repository:

- Upstream: https://github.com/owpengram/owpengram-android-client
- Pinned upstream commit: `93aef4e249ed99b82ff90fa07b2c16297be87756`
- License: GNU GPL v2 or later; preserve the upstream license and notices.
- Build module: `:TMessagesProj_AppStandalone`
- CI output: ARM64 debug APK, uploaded as a GitHub Actions artifact for 14 days.

## Server connection

This OpenGram version has a built-in multi-server picker. The APK does not bake a public server address or a private RSA key into the binary. On first launch, choose **Add server** and enter the KanyeGram Telesrv address and MTProto port. The client requests the public descriptor from `/owpengram/server-info` and reads the server's public key and DC configuration.

The server must actually be running and expose the descriptor before login can succeed. Building the APK does not start Telesrv or prove server compatibility. After the APK build succeeds, verify the descriptor, then test registration, login, sending and receiving messages against the live server.

## Build and signing

The workflow creates an ephemeral CI-only debug keystore to make an installable test APK. It is not a production release key and must not be reused for public releases. A production release requires a separately generated signing key stored only in protected GitHub Actions secrets, plus a release workflow and verified upgrade/signature policy.

The workflow pins the upstream source commit so a future upstream update cannot silently change the build. Update the pin only after reviewing upstream changes and running the full build and integration tests.
