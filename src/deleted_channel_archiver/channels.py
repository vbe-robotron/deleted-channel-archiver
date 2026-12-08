import os
from urllib.parse import unquote

import yt_dlp

from .common import build_archive_opts
from .config import load_config


def derive_name(url):
    """チャンネル URL から表示用の名前を推定する。"""
    handle = unquote(url.rstrip("/").rsplit("/", 1)[-1]).lstrip("@")
    return handle or "channel"


def sanitize(name):
    """ディレクトリ名に使えない文字を置き換える。"""
    return "".join("_" if c in '/\\:*?"<>|' else c for c in name).strip() or "channel"


def _toml_string(value):
    return value.replace("\\", "\\\\").replace('"', '\\"')


def add_channel(path, url, name=None):
    config = load_config(path)
    existing = {channel.get("url") for channel in config.get("channels", [])}
    if url in existing:
        print(f"既に登録済みです: {url}")
        return
    name = name or derive_name(url)
    with open(path, "a", encoding="utf-8") as f:
        f.write("\n[[channels]]\n")
        f.write(f'name = "{_toml_string(name)}"\n')
        f.write(f'url = "{_toml_string(url)}"\n')
    print(f"追加しました: {name} <{url}>")


def download_channel(channel, download_dir, limit=None):
    name = sanitize(channel.get("name") or derive_name(channel["url"]))
    channel_dir = os.path.join(download_dir, name)
    opts = build_archive_opts(channel_dir, limit=limit)
    print(f"\n=== {name} ===")
    print(f"URL: {channel['url']}")
    print(f"保存先: {channel_dir}")
    with yt_dlp.YoutubeDL(opts) as ydl:
        ydl.download([channel["url"]])
