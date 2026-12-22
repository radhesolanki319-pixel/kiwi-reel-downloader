#!/usr/bin/env python3
"""Kiwi Reel Downloader — Instagram reel + YouTube shorts/video link se download.
Sirf public video. Private/login wala nahi chalega.
"""
import json, os, re, shutil, subprocess, tempfile, threading, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

YTDLP = (os.environ.get("YTDLP") or shutil.which("yt-dlp")
         or os.path.expanduser("~/workspace/tools/ytvenv/bin/yt-dlp"))
PORT = int(os.environ.get("PORT") or 8765)
HOST = "0.0.0.0" if os.environ.get("PORT") else "127.0.0.1"
DLDIR = os.path.expanduser("~/workspace/reel-downloader/downloads")
if not os.path.isdir(os.path.dirname(DLDIR)):
    DLDIR = tempfile.gettempdir()
os.makedirs(DLDIR, exist_ok=True)
ALLOWED = ("youtube.com", "youtu.be", "instagram.com")
LOCK = threading.Lock()

PAGE = """<!doctype html>
<html lang="hi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Kiwi Reel Downloader</title>
<style>
*{box-sizing:border-box} body{margin:0;font-family:system-ui,sans-serif;background:#111827;color:#f9fafb;padding:20px}
.box{max-width:520px;margin:8vh auto;background:#1f2937;border-radius:20px;padding:24px}
h1{font-size:26px;margin:0 0 6px} p{color:#d1d5db;line-height:1.5}
input,select,button{width:100%;font-size:17px;padding:14px;border-radius:12px;border:0;margin-top:12px}
input{background:#111827;color:#fff;border:1px solid #4b5563}
select{background:#111827;color:#fff}
button{background:#ec4899;color:#fff;font-weight:700;cursor:pointer}
button:disabled{opacity:.55}
#msg{margin-top:16px;white-space:pre-wrap;line-height:1.5}
.small{font-size:14px;color:#9ca3af}
</style></head><body><div class="box">
<h1>🎬 Reel Downloader</h1>
<p>Instagram reel ya YouTube Shorts/video ka link daalo, Download dabao. Video phone me save ho jayega.</p>
<input id="url" type="url" inputmode="url" placeholder="Link yaha chipkao (paste karo)">
<select id="q">
<option value="best">Full quality (sabse achhi, badi file)</option>
<option value="small">Chhoti file (720p tak, jaldi)</option>
</select>
<button id="btn" onclick="go()">⬇️ Download karo</button>
<div id="msg"></div>
<p class="small">Sirf public video chalega. Private account wala nahi hoga. Badi video me 1-2 minute lag sakta hai, page band mat karna.</p>
</div>
<script>
async function go(){
  const url=document.getElementById('url').value.trim();
  const q=document.getElementById('q').value;
  const msg=document.getElementById('msg'), btn=document.getElementById('btn');
  if(!url){msg.textContent='Pehle link daalo 🙂';return;}
  btn.disabled=true; msg.textContent='Download ho raha hai... ruko, page band mat karna ⏳';
  try{
    const r=await fetch('/download',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url:url,quality:q})});
    if(!r.ok){const t=await r.text(); throw new Error(t||('Galti '+r.status));}
    const blob=await r.blob();
    let name='video.mp4';
    const cd=r.headers.get('Content-Disposition')||'';
    const m=cd.match(/filename="?([^"]+)"?/); if(m) name=decodeURIComponent(m[1]);
    const a=document.createElement('a'); a.href=URL.createObjectURL(blob); a.download=name;
    document.body.appendChild(a); a.click(); a.remove();
    msg.textContent='Ho gaya ✅ Video download ho gaya, Downloads me dekho.';
  }catch(e){ msg.textContent='Nahi hua 😕\\n'+e.message+'\\nLink check karke fir try karo, ya link Kiwi ko chat me bhej do.'; }
  btn.disabled=false;
}
document.getElementById('url').addEventListener('keydown',e=>{if(e.key==='Enter')go();});
</script></body></html>"""

def clean_name(s):
    s = re.sub(r'[\\/:*?"<>|\n\r]+', ' ', s or 'video').strip()
    return (s[:80] or 'video')

class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass
    def send_text(self, code, text, ctype="text/plain; charset=utf-8"):
        b = text.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)
    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self.send_text(200, PAGE, "text/html; charset=utf-8")
        elif self.path == "/health":
            self.send_text(200, "ok")
        else:
            self.send_text(404, "nahi mila")
    def do_POST(self):
        if self.path != "/download":
            self.send_text(404, "nahi mila"); return
        try:
            n = int(self.headers.get("Content-Length") or 0)
            data = json.loads(self.rfile.read(n) or b"{}")
            url = str(data.get("url") or "").strip()
            quality = str(data.get("quality") or "best")
        except Exception:
            self.send_text(400, "Link samajh nahi aaya"); return
        # share text me se link nikaalo
        m = re.search(r'https?://[^\s]+', url)
        if m: url = m.group(0).rstrip(').,')
        host = (urllib.parse.urlparse(url).hostname or "").lower()
        if not any(host == a or host.endswith("." + a) for a in ALLOWED):
            self.send_text(400, "Sirf Instagram ya YouTube ka link chalega"); return
        if not LOCK.acquire(blocking=False):
            self.send_text(429, "Ek download pehle se chal raha hai, thodi der ruko"); return
        try:
            # Full quality: sabse badi resolution, fir fps,
            # fir bitrate — quality ghata kar nahi.
            fmt = ("bv*[height<=720]+ba/b[height<=720]/b" if quality == "small"
                   else "bv*+ba/b")
            with tempfile.TemporaryDirectory(dir=DLDIR) as td:
                cmd = [YTDLP, "--no-playlist", "--max-filesize", "500M",
                       "--socket-timeout", "30", "-f", fmt,
                       "--format-sort", "res,fps,vbr,abr",
                       "--merge-output-format", "mp4",
                       "-o", os.path.join(td, "%(title).80s.%(ext)s"), url]
                p = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
                files = [os.path.join(td, f) for f in os.listdir(td)
                         if f.lower().endswith((".mp4", ".webm", ".mkv", ".mov"))]
                if p.returncode != 0 or not files:
                    err = (p.stderr or p.stdout or "").strip().splitlines()
                    tail = err[-1] if err else "download nahi hua"
                    if "login" in tail.lower() or "private" in tail.lower() or "rate-limit" in tail.lower():
                        tail = "Yeh video public nahi hai ya Instagram ne rok diya. Private wala nahi chalega."
                    self.send_text(502, tail[:300]); return
                path = max(files, key=os.path.getsize)
                name = clean_name(os.path.splitext(os.path.basename(path))[0]) + os.path.splitext(path)[1]
                size = os.path.getsize(path)
                self.send_response(200)
                self.send_header("Content-Type", "video/mp4")
                self.send_header("Content-Length", str(size))
                self.send_header("Content-Disposition",
                    "attachment; filename*=UTF-8''" + urllib.parse.quote(name))
                self.end_headers()
                with open(path, "rb") as f:
                    while True:
                        chunk = f.read(1024 * 256)
                        if not chunk: break
                        self.wfile.write(chunk)
        except subprocess.TimeoutExpired:
            self.send_text(504, "Bohot der lag gayi, fir try karo ya chhoti file wala option lo")
        except BrokenPipeError:
            pass
        except Exception as e:
            try: self.send_text(500, "Galti ho gayi: " + str(e)[:200])
            except Exception: pass
        finally:
            LOCK.release()

if __name__ == "__main__":
    print(f"Reel downloader http://{HOST}:{PORT}", flush=True)
    ThreadingHTTPServer((HOST, PORT), H).serve_forever()
