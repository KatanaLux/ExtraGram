#!/usr/bin/env bash
# ExtraGram: updates the login-code bot (adds gramsrv OTP webhook support). Keeps token and data.
# Run on the server:  cd /root && curl -fsSLO https://raw.githubusercontent.com/KatanaLux/ExtraGram/main/server/update-bot.sh && bash update-bot.sh
set -euo pipefail
BOT=/root/tgbot
BASE=https://raw.githubusercontent.com/KatanaLux/ExtraGram/main/server
[ -f "$BOT/.env" ] || { echo "ERROR: $BOT/.env not found (run install-bot.sh first)"; exit 1; }
for f in bot.py Dockerfile docker-compose.yml; do curl -fsSL "$BASE/tgbot/$f" -o "$BOT/$f"; done
if ! grep -q '^OTP_WEBHOOK_SECRET=' "$BOT/.env"; then
  echo "OTP_WEBHOOK_SECRET=$(openssl rand -hex 24)" >> "$BOT/.env"
fi
cd "$BOT" && docker compose up -d --build
sleep 4
echo "health: $(curl -s -m 5 http://127.0.0.1:2800/health)"
echo
echo "Secret for gramsrv (TELESRV_OTP_WEBHOOK_SECRET):"
grep '^OTP_WEBHOOK_SECRET=' "$BOT/.env" | cut -d= -f2
