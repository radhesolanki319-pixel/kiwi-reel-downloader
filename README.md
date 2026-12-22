# Kiwi Reel Downloader

Instagram reel / YouTube Shorts-video ka link daalo, video download ho jayega.
Sirf public video chalega, private/login wala nahi.

## Kaise chale
- Render par: is repo se Blueprint deploy karo (`render.yaml` taiyaar hai).
  Service banne ke baad jo `https://...onrender.com` link mile, wahi phone par kholo.
  Free service so jati hai, pehli baar khulne me ~1 minute lag sakta hai.
- Muse computer par local: `bash start.sh` (server 127.0.0.1:8765).
  Cloudflare quick tunnel is computer se band hai (egress proxy TLS rokta hai),
  isliye local page phone par seedha nahi khulta.

## Test proof (2026-12-22)
- YouTube Shorts link -> page se MP4 download, HTTP 200, 1.8 MB, 48 sec video.
- Instagram public reel link -> page se MP4 download, HTTP 200, 17 MB (720p), 85 sec video.
- Dono bina login ke chale (yt-dlp).

## Seema
- Ek baar me ek download, max 300 MB.
- Instagram/YouTube kabhi rok de toh link Kiwi ko chat me bhej do, woh download karke bhej degi.
