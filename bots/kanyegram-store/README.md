# KanyeGram Store Bot

A separate polling-based Telegram bot.

- /start: demo number label, shop, profile.
- /admin: restricted to ADMIN_IDS; assign a custom display label and grant internal Gram/Stars units.
- SQLite persistence and admin grant ledger.

Generated +7 000 labels and manually assigned labels are display-only; they are not phone lines and cannot receive SMS or calls. Gram and Stars are internal bookkeeping only, not real tokens or Telegram Stars. Actual Telegram Stars must use Telegram's supported payment flow; real Gram requires a separately secured wallet integration.

## Run
Copy .env.example to .env, set BOT_TOKEN and ADMIN_IDS locally, then run `docker compose --env-file .env -f compose.bot.yaml up -d --build`. Never commit .env or share the bot token.
