import argparse

from . import __version__
from .channels import add_channel, derive_name, download_channel
from .config import (
    DEFAULT_CONFIG,
    ensure_config,
    load_config,
    resolve_download_dir,
)
from .metadata import integrate_downloads
from .wayback import collect_video_ids, download_videos


def _add_config_argument(parser):
    parser.add_argument(
        "--config",
        default=DEFAULT_CONFIG,
        help=f"設定ファイル (既定: {DEFAULT_CONFIG})",
    )


def build_parser():
    parser = argparse.ArgumentParser(
        prog="deleted-channel-archiver",
        description=(
            "YouTube チャンネルの動画を保存する汎用アーカイバー。"
            "現行チャンネルと Wayback Machine の両方に対応します。"
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")

    channels = subparsers.add_parser(
        "channels",
        help="登録した現行チャンネルを取得する",
        description="設定ファイルに登録した現行チャンネルを yt-dlp で取得します。",
    )
    _add_config_argument(channels)
    channels.add_argument(
        "--download-dir",
        default=None,
        help="保存先ディレクトリ（設定ファイルの [download].dir を上書き）",
    )
    channels.add_argument(
        "--limit",
        type=int,
        default=None,
        help="各チャンネルで取得する動画数の上限",
    )
    channels.add_argument(
        "--only",
        default=None,
        help="指定した名前のチャンネルだけを対象にする",
    )
    channels.add_argument(
        "--list",
        action="store_true",
        dest="list_only",
        help="登録チャンネルを一覧表示して終了する",
    )
    channels.add_argument(
        "--add",
        metavar="URL",
        default=None,
        help="指定したチャンネル URL を設定ファイルに追記する",
    )
    channels.add_argument(
        "--name",
        default=None,
        help="--add 時に使うチャンネル名",
    )
    channels.set_defaults(handler=_run_channels)

    wayback = subparsers.add_parser(
        "wayback",
        help="Wayback Machine から削除済みチャンネルの動画を取得する",
        description=(
            "設定ファイルの [[snapshots]] に記載した Wayback Machine の"
            "スナップショットから動画 ID を抽出します。"
        ),
    )
    _add_config_argument(wayback)
    wayback.add_argument(
        "--download",
        action="store_true",
        help="抽出した動画を Wayback Machine 経由で取得する",
    )
    wayback.add_argument(
        "--download-dir",
        default=None,
        help="保存先ディレクトリ（設定ファイルの [download].dir を上書き）",
    )
    wayback.add_argument(
        "--limit",
        type=int,
        default=None,
        help="取得する動画数の上限",
    )
    wayback.set_defaults(handler=_run_wayback)

    integrate = subparsers.add_parser(
        "integrate",
        help="取得済み動画へメタデータとサムネイルを統合する",
        description=(
            "既存の動画にタイトル・説明・サムネイルを埋め込み、"
            "不足しているメタデータを補完します。"
        ),
    )
    integrate.add_argument(
        "--download-dir",
        default="downloads",
        help="対象ディレクトリ (既定: downloads)",
    )
    integrate.add_argument(
        "--force",
        action="store_true",
        help="統合済みの動画にも再適用する",
    )
    integrate.set_defaults(handler=_run_integrate)

    return parser


def _load_or_report(path):
    try:
        return load_config(path)
    except FileNotFoundError:
        print(f"設定ファイルが見つかりません: {path}")
        return None
    except Exception as error:
        print(f"設定ファイルを読み込めません: {path}: {error}")
        return None


def _run_channels(args):
    if args.add:
        ensure_config(args.config)
        add_channel(args.config, args.add, args.name)
        return 0

    config = _load_or_report(args.config)
    if config is None:
        return 1

    channels = config.get("channels", [])
    download_dir = resolve_download_dir(config, args.download_dir)

    if args.only:
        channels = [
            channel
            for channel in channels
            if (channel.get("name") or derive_name(channel["url"])) == args.only
        ]

    if args.list_only:
        if not channels:
            print("登録チャンネルはありません。")
        for channel in channels:
            print(f"{channel.get('name') or derive_name(channel['url'])}\t{channel['url']}")
        return 0

    if not channels:
        print("対象チャンネルがありません。")
        return 1

    print(f"=== {len(channels)} チャンネルを取得 ({download_dir}) ===")
    failures = []
    for channel in channels:
        try:
            download_channel(channel, download_dir, args.limit)
        except Exception as error:
            name = channel.get("name") or derive_name(channel["url"])
            print(f"  ⚠️ スキップ ({name}): {error}")
            failures.append(name)

    integrate_downloads(download_dir)

    print("\n=== 完了 ===")
    if failures:
        print(f"失敗/スキップ: {', '.join(failures)}")
        return 1
    return 0


def _run_wayback(args):
    config = _load_or_report(args.config)
    if config is None:
        return 1

    snapshots = config.get("snapshots", [])
    if not snapshots:
        print(
            "スナップショットがありません。"
            "設定ファイルの [[snapshots]] に timestamp と url を追加してください。"
        )
        return 1

    download_dir = resolve_download_dir(config, args.download_dir)
    video_ids = collect_video_ids(snapshots)

    print(f"\n=== 抽出されたユニークな動画 ID: {len(video_ids)} 件 ===")
    for video_id in sorted(video_ids):
        print(f"https://www.youtube.com/watch?v={video_id}")

    if args.download and video_ids:
        targets = sorted(video_ids)
        if args.limit is not None:
            targets = targets[: args.limit]
        download_videos(targets, download_dir)
        integrate_downloads(download_dir)

    return 0


def _run_integrate(args):
    integrate_downloads(args.download_dir, args.force)
    return 0


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not hasattr(args, "handler"):
        parser.print_help()
        return 1
    return args.handler(args)
