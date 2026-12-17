import os, glob, tempfile, uuid
from urllib.parse import urlparse
from flask import Flask, request, jsonify, send_file, send_from_directory, after_this_request
import yt_dlp

BASE = os.path.dirname(os.path.abspath(__file__))
TMP = tempfile.gettempdir()
ALLOWED = ("tiktok.com", "instagram.com", "facebook.com", "fb.watch", "fb.com")

app = Flask(__name__)


def allowed(url):
    host = (urlparse(url).hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in ALLOWED)


def base_opts():
    return {"quiet": True, "noplaylist": True, "socket_timeout": 30}


@app.get("/")
def home():
    return send_from_directory(BASE, "index.html")


@app.get("/health")
def health():
    return jsonify(ok=True)


@app.get("/info")
def info():
    url = request.args.get("url", "").strip()
    if not allowed(url):
        return jsonify(error="الموقع بيدعم تيك توك وفيسبوك بس"), 400
    try:
        with yt_dlp.YoutubeDL({**base_opts(), "skip_download": True}) as ydl:
            d = ydl.extract_info(url, download=False)
        heights = sorted({f.get("height") for f in d.get("formats", [])
                          if f.get("height") and f.get("vcodec") != "none"}, reverse=True)
        qualities = [h for h in heights if h in (1080, 720, 480, 360)] or heights[:3]
        return jsonify(title=d.get("title"), thumbnail=d.get("thumbnail"),
                       duration=d.get("duration"), uploader=d.get("uploader"),
                       qualities=qualities)
    except Exception as e:
        return jsonify(error=str(e)[:300]), 500


@app.get("/download")
def download():
    url = request.args.get("url", "").strip()
    if not allowed(url):
        return jsonify(error="الموقع بيدعم تيك توك وفيسبوك بس"), 400
    q = request.args.get("q", "best")
    stem = os.path.join(TMP, f"monem_{uuid.uuid4().hex}")
    opts = {**base_opts(), "outtmpl": stem + ".%(ext)s"}
    if q == "audio":
        opts.update(format="bestaudio/best",
                    postprocessors=[{"key": "FFmpegExtractAudio", "preferredcodec": "mp3"}])
    elif q == "best":
        opts.update(format="bv*+ba/b", merge_output_format="mp4")
    else:
        h = int(q) if q.isdigit() else 720
        opts.update(format=f"bv*[height<={h}]+ba/b[height<={h}]/b", merge_output_format="mp4")
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            d = ydl.extract_info(url, download=True)
        files = glob.glob(stem + ".*")
        if not files:
            raise RuntimeError("ما اتنزّل أي ملف")
        path = files[0]
        title = "".join(c for c in (d.get("title") or "video") if c not in '\\/:*?"<>|')[:80]

        @after_this_request
        def cleanup(resp):
            for f in glob.glob(stem + ".*"):
                try: os.remove(f)
                except OSError: pass
            return resp

        return send_file(path, as_attachment=True, download_name=title + os.path.splitext(path)[1])
    except Exception as e:
        for f in glob.glob(stem + ".*"):
            try: os.remove(f)
            except OSError: pass
        return jsonify(error=str(e)[:300]), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
