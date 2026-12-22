#!/bin/bash
# Reel downloader server + cloudflare quick tunnel chalu karo.
# Tunnel ka link har baar badal sakta hai — naya link tunnel.log me milega.
cd ~/workspace/reel-downloader || exit 1
mkdir -p downloads
if ! curl -s -m 3 http://127.0.0.1:8765/health >/dev/null 2>&1; then
  nohup python3 server.py > server.log 2>&1 &
  sleep 2
fi
curl -s -m 3 http://127.0.0.1:8765/health; echo " <- server"
if ! pgrep -f "cloudflared tunnel --url http://127.0.0.1:8765" >/dev/null; then
  nohup ~/workspace/tools/cloudflared tunnel --url http://127.0.0.1:8765 > tunnel.log 2>&1 &
  sleep 8
fi
grep -o "https://[a-z0-9-]*\.trycloudflare\.com" tunnel.log | grep -v api.trycloudflare | tail -1
