import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse


def _cmd():
    exe = shutil.which("yt-dlp")
    return [exe] if exe else [sys.executable, "-m", "yt_dlp"]


_COOKIE_COPIES = {}


def cookie_args():
    master = None
    for path in (
        os.environ.get("YTDLP_COOKIES"),
        "/app/musicbot/www.youtube.com_cookies.txt",
        "/app/www.youtube.com_cookies.txt",
    ):
        if path and os.path.isfile(path):
            master = path
            break
    if not master:
        return []
    copy_path = f"/tmp/yt_cookies_{os.getpid()}.txt"
    try:
        shutil.copyfile(master, copy_path)
    except OSError:
        return ["--cookies", master]
    _COOKIE_COPIES[copy_path] = master
    return ["--cookies", copy_path]


def refresh_cookie_master(args):
    if "--cookies" not in args:
        return
    copy_path = args[args.index("--cookies") + 1]
    master = _COOKIE_COPIES.get(copy_path)
    if not master:
        return
    try:
        content = Path(copy_path).read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return
    names = []
    for line in content.splitlines():
        parts = line.split("\t")
        if len(parts) >= 7:
            names.append(parts[5])
    if "SAPISID" in names:
        try:
            shutil.copyfile(copy_path, master)
        except OSError:
            pass


def _yt_dlp_json(target, flat=False):
    cmd = [*_cmd(), "--dump-single-json", "--geo-bypass", *cookie_args()]
    cmd.append("--flat-playlist" if flat else "--no-playlist")
    cmd.append(str(target))
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    refresh_cookie_master(cmd)
    if result.returncode:
        lines = [line for line in result.stderr.splitlines() if line.strip()]
        raise RuntimeError(lines[-1] if lines else "yt-dlp failed")
    return json.loads(result.stdout)


def _first(data):
    return data["entries"][0] if data.get("entries") else data


def searchYt(query, is_videoId=False):
    query = str(query)
    if "://" in query:
        target = query
    elif is_videoId:
        target = f"https://www.youtube.com/watch?v={query}"
    else:
        target = f"ytsearch1:{query}"
    flat = "://" not in query and not is_videoId
    try:
        entry = _first(_yt_dlp_json(target, flat=flat))
    except Exception:
        entry = _first(_yt_dlp_json(target, flat=True))
    link = entry.get("webpage_url") or entry.get("url")
    if not link and entry.get("id"):
        link = f"https://www.youtube.com/watch?v={entry['id']}"
    return entry.get("title"), entry.get("duration"), link


def searchPlaylist(query):
    data = _yt_dlp_json(str(query), flat=True)
    return data.get("title"), len(data.get("entries") or [])


def extract_playlist_id(url):
    parsed_url = urlparse(url)
    query_params = parse_qs(parsed_url.query)
    playlist_id = query_params.get("list", [None])[0]
    return playlist_id


def extract_video_id(url):
    parsed_url = urlparse(url)
    if parsed_url.hostname == "youtu.be":
        video_id = parsed_url.path[1:]
    else:
        query_params = parse_qs(parsed_url.query)
        video_id = query_params.get("v", [None])[0]
    return video_id
