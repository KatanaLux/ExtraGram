#!/usr/bin/env bash
# ExtraGram: installs the login-code bot and patches Teamgram to send codes to it.
# Run on the server:  cd /root && curl -fsSLO https://raw.githubusercontent.com/KatanaLux/ExtraGram/main/server/install-bot.sh && bash install-bot.sh
set -euo pipefail

TG=/root/teamgram-server
BOT=/root/tgbot
BASE=https://raw.githubusercontent.com/KatanaLux/ExtraGram/main/server

[ -d "$TG" ] || { echo "ERROR: $TG not found"; exit 1; }
command -v docker >/dev/null || { echo "ERROR: docker not installed"; exit 1; }

NET_NAME=$(docker network ls --format '{{.Name}}' | grep teamgram_net | head -1 || true)
[ -n "$NET_NAME" ] || { echo "ERROR: docker network *teamgram_net* not found (start the env stack first)"; exit 1; }
echo "Docker network: $NET_NAME"

read -rsp "Bot token from @BotFather (input hidden): " BOT_TOKEN; echo
[ -n "$BOT_TOKEN" ] || { echo "ERROR: empty token"; exit 1; }
read -rp "Your Telegram user id(s), comma separated (empty = anyone can get numbers): " ALLOWED_IDS

mkdir -p "$BOT/data"
for f in bot.py Dockerfile docker-compose.yml; do
  curl -fsSL "$BASE/tgbot/$f" -o "$BOT/$f"
done

if [ -f "$BOT/.env" ] && grep -q '^BOT_SECRET=' "$BOT/.env"; then
  SECRET=$(grep '^BOT_SECRET=' "$BOT/.env" | cut -d= -f2)
else
  SECRET=$(openssl rand -hex 24)
fi
umask 077
cat > "$BOT/.env" <<ENVEOF
BOT_TOKEN=$BOT_TOKEN
BOT_SECRET=$SECRET
ALLOWED_USER_IDS=$ALLOWED_IDS
NET_NAME=$NET_NAME
ENVEOF
chmod 600 "$BOT/.env"

# --- patch Teamgram sources ---
mkdir -p "$TG/pkg/code/bot"
curl -fsSL "$BASE/patches/bot_verify_code.go" -o "$TG/pkg/code/bot/bot_verify_code.go"

python3 - "$TG" "$SECRET" <<'PY'
import re, sys
tg, secret = sys.argv[1], sys.argv[2]

p = f"{tg}/pkg/code/send_sms_helper.go"
s = open(p).read()
if "code/bot" not in s:
    s = s.replace('\t"github.com/teamgram/teamgram-server/pkg/code/none"',
                  '\t"github.com/teamgram/teamgram-server/pkg/code/bot"\n\t"github.com/teamgram/teamgram-server/pkg/code/none"')
    s = s.replace('\tcase "none":', '\tcase "bot":\n\t\treturn bot.New(c)\n\tcase "none":', 1)
    open(p, "w").write(s)
assert 'case "bot"' in open(p).read(), "failed to patch send_sms_helper.go"

for y in ("etc", "etc2"):
    p = f"{tg}/teamgramd/{y}/bff.yaml"
    lines = open(p).read().split("\n")
    out, inblock = [], False
    for ln in lines:
        if ln.startswith("Code:"):
            inblock = True
        elif inblock and ln and not ln.startswith(" "):
            inblock = False
        if inblock:
            if re.match(r"\s+Name:", ln):
                ln = '  Name: "bot"'
            elif re.match(r"\s+SendCodeUrl:", ln):
                ln = '  SendCodeUrl: "http://tgbot:8181/code"'
            elif re.match(r"\s+Secret:", ln):
                ln = f'  Secret: "{secret}"'
        out.append(ln)
    open(p, "w").write("\n".join(out))
    txt = open(p).read()
    assert 'Name: "bot"' in txt, f"failed to patch {p}"
print("Teamgram patched")
PY

cd "$BOT" && docker compose up -d --build
echo
echo "Bot started. Check:  docker logs tgbot --tail 20"
echo "NEXT: rebuild Teamgram so it picks up the patch:"
echo "  cd $TG && docker compose -f docker-compose.yaml up -d --build"
