import os
import shutil

FILENAME_TEMPLATE = (
    "%(upload_date>%Y-%m-%d|undated)s - %(title).160B [%(id)s].%(ext)s"
)

POSTPROCESSORS = (
    {"key": "FFmpegMetadata", "add_metadata": True},
    {"key": "FFmpegThumbnailsConvertor", "format": "jpg"},
    {"key": "EmbedThumbnail", "already_have_thumbnail": True},
)


def video_outtmpl(download_dir):
    return os.path.join(download_dir, FILENAME_TEMPLATE)


def apply_archive_options(opts):
    opts["allow_playlist_files"] = False
    opts["writethumbnail"] = True
    opts["writeinfojson"] = True
    opts["writedescription"] = True
    postprocessors = list(opts.get("postprocessors") or [])
    postprocessors.extend(dict(pp) for pp in POSTPROCESSORS)
    opts["postprocessors"] = postprocessors
    return opts


def find_js_runtime():
    return next(
        (runtime for runtime in ("deno", "node", "bun") if shutil.which(runtime)),
        None,
    )


def build_archive_opts(
    download_dir,
    *,
    limit=None,
    retries=5,
    fragment_retries=5,
    noprogress=False,
):
    """yt-dlp の共通オプションを組み立てる。"""
    os.makedirs(download_dir, exist_ok=True)
    opts = {
        "outtmpl": video_outtmpl(download_dir),
        "format": "bv*+ba/b",
        "merge_output_format": "mp4",
        "ignoreerrors": True,
        "retries": retries,
        "fragment_retries": fragment_retries,
        "download_archive": os.path.join(download_dir, "archive.txt"),
        "quiet": False,
        "no_warnings": True,
        "noprogress": noprogress,
        "remote_components": {"ejs:github"},
    }
    apply_archive_options(opts)
    runtime = find_js_runtime()
    if runtime:
        opts["js_runtimes"] = {runtime: {"path": None}}
    if limit is not None:
        opts["playlistend"] = limit
    return opts
