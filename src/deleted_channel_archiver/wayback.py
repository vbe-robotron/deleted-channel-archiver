import os
import re
import time

import httpx
import yt_dlp

from .common import build_archive_opts

VIDEO_ID_PATTERNS = (
    re.compile(r"/watch\?v=([a-zA-Z0-9_-]{11})"),
    re.compile(r"/shorts/([a-zA-Z0-9_-]{11})"),
    re.compile(r"youtu\.be/([a-zA-Z0-9_-]{11})"),
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
    ),
    "Accept-Language": "ja,en;q=0.9",
}


def extract_video_ids(html_content):
    """HTML から動画 ID を抽出する。"""
    video_ids = set()
    for pattern in VIDEO_ID_PATTERNS:
        video_ids.update(pattern.findall(html_content))
    return video_ids


def snapshot_url(timestamp, original_url):
    return f"https://web.archive.org/web/{timestamp}/{original_url}"


def fetch_with_retry(client, url, max_retries=5, base_wait=10):
    """429/5xx を指数バックオフでリトライする。"""
    response = None
    for attempt in range(max_retries):
        response = client.get(url)
        if response.status_code == 429 or response.status_code >= 500:
            wait = base_wait * (2**attempt)
            print(
                f"  … HTTP {response.status_code}、{wait}秒待機して再試行 "
                f"({attempt + 1}/{max_retries})"
            )
            time.sleep(wait)
            continue
        response.raise_for_status()
        return response
    response.raise_for_status()
    return response


def _snapshot_target(snapshot):
    timestamp = str(snapshot.get("timestamp", "")).strip()
    original_url = snapshot.get("url") or snapshot.get("original")
    if not timestamp or not original_url:
        raise ValueError("timestamp と url が必要です")
    return timestamp, original_url


def collect_video_ids(snapshots, wait=5):
    """設定されたスナップショットから動画 ID を収集する。"""
    all_video_ids = set()
    with httpx.Client(
        http2=True, headers=HEADERS, timeout=60, follow_redirects=True
    ) as client:
        for index, snapshot in enumerate(snapshots, 1):
            try:
                timestamp, original_url = _snapshot_target(snapshot)
            except ValueError as error:
                print(f"  ⚠️ スナップショット {index} をスキップ: {error}")
                continue

            url = snapshot_url(timestamp, original_url)
            print(f"取得中: {url}")
            try:
                response = fetch_with_retry(client, url)
                response.encoding = response.charset_encoding or "utf-8"
                video_ids = extract_video_ids(response.text)
                all_video_ids.update(video_ids)
                print(f"  -> {len(video_ids)} 件の動画 ID を検出")
            except Exception as error:
                print(f"  ⚠️ 取得失敗: {error}")

            if index < len(snapshots):
                time.sleep(wait)
    return all_video_ids


def download_videos(video_ids, download_dir="downloads"):
    """抽出した動画 ID を Wayback Machine 経由で取得する。"""
    opts = build_archive_opts(
        download_dir, retries=3, fragment_retries=3, noprogress=True
    )
    urls = [
        f"https://web.archive.org/web/https://www.youtube.com/watch?v={video_id}"
        for video_id in sorted(video_ids)
    ]
    print(f"\n=== Wayback Machine から {len(urls)} 件を取得 ({download_dir}) ===")
    with yt_dlp.YoutubeDL(opts) as ydl:
        for index, url in enumerate(urls, 1):
            print(f"[{index}/{len(urls)}] {url}")
            try:
                ydl.download([url])
            except Exception as error:
                print(f"  ⚠️ スキップ: {error}")
                continue
