# KanyeGram integration audit

Date: 2026-12-30

## Scope

This audit checks the repository's current integration boundaries. It does not claim that the VPS is reachable or that services are deployed.

## Confirmed repository facts

- The repository is a Go MTProto server project. Its README describes real MTProto transport, account/session handling, chats, media, gifts, bots, and administration.
- The server's built-in admin UI is embedded in the Go admin binary and exposes authenticated API routes. Existing routes include account management, Stars grants/debits, gifts, moderation, payments, storage, and audit logs.
- The Docker deployment template requires independently generated secrets and documents that the fixed development OTP code is only for loopback development.
- OTP delivery is owned by Telesrv: it generates, stores, expires, verifies, and consumes codes. A delivery webhook only sends an already-issued code. The example webhook's delivery adapter is explicitly a no-op and is not a real SMS provider.
- The current Android workflow on `kanyegram-android-client` clones `iamxvbaba/gramsrv-telegram` at a pinned commit. It does not clone the OpenGram repository directly.
- The current Store Bot on `kanyegram-store-bot` stores users, virtual labels, Gram, Stars, and its ledger in a local SQLite database at `/data/store.sqlite3`. It does not call the Telesrv API or share the server's PostgreSQL database.

## Blocking integration gaps

1. **Android source and compatibility:** the existing workflow is not an OpenGram build. Before replacing it, inspect the actual OpenGram repository, its license, build system, server-discovery flow, and MTProto compatibility. Keep the current workflow intact until a verified replacement builds.
2. **Shared identity and balances:** the Store Bot's private SQLite database is not authoritative for Telesrv accounts. A server-side API and a stable identity-linking design are needed before balances or labels can be synchronized safely.
3. **Registration OTP:** Telesrv's webhook contract can deliver codes, but a real SMS/email provider or a separately verified Telegram-account linking flow is required. A Telegram bot cannot safely infer that a Telegram ID owns an arbitrary phone number.
4. **Gram semantics:** the repository already has Telegram Stars-related administrative operations, but the Store Bot's local `gram` integer is not a blockchain asset. Define Gram as an internal ledger unit unless a verifiable TON integration is implemented.
5. **Deployment:** repository inspection does not establish that the VPS is currently running Telesrv or that the MTProto descriptor endpoint is reachable. Deployment and live verification must be performed separately.

## Safe implementation order

1. Preserve current branches and deployment data; inspect the VPS and backups before any deployment mutation.
2. Verify the OpenGram source and build it in CI without changing the existing APK workflow.
3. Define the authoritative account-linking model and server-side API for virtual labels and internal Gram.
4. Move Store Bot operations behind that API; add idempotency, transactional ledger entries, admin audit, and authorization checks.
5. Integrate registration delivery only after the owner-verification and real provider path are established.
6. Add integration tests across server, bot, admin UI, and Android client.
7. Deploy only after staging checks and backup verification.

## Acceptance criteria

- No service stores an independent authoritative balance.
- Bot admin actions are authenticated, permission-checked, idempotent, and auditable.
- Virtual labels are clearly identified as non-phone identifiers.
- Internal Gram and internal Stars are never represented as real TON or Telegram Stars.
- OTP codes are never logged or delivered to an unverified recipient.
- The Android build is reproducible and its source repository and commit are recorded.
- A release is not called production-ready until real provider credentials, live deployment checks, security checks, and integration tests have passed.

## Explicit non-claims

This audit does not claim that the VPS is online, that the Store Bot token is valid, that OTP delivery is configured, or that a production APK exists.
