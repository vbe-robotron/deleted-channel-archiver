# deleted-channel-archiver

[![PyPI](https://img.shields.io/pypi/v/deleted-channel-archiver.svg)](https://pypi.org/project/deleted-channel-archiver/)
[![Python](https://img.shields.io/pypi/pyversions/deleted-channel-archiver.svg)](https://pypi.org/project/deleted-channel-archiver/)

YouTube チャンネルの動画をローカルへ保存する汎用アーカイバーです。現行チャンネルから [yt-dlp](https://github.com/yt-dlp/yt-dlp) で取得するほか、Wayback Machine に残る過去のチャンネルページから動画 ID を抽出し、削除済み・非公開になったチャンネルの映像も取得できます。

*YouTube channel archiver for live and deleted channels.*

## 特徴

- **現行チャンネルの一括取得** — `archive.toml` に登録したチャンネルの動画をまとめて取得
- **Wayback Machine 経由の取得** — 過去の YouTube チャンネルページ（アーカイブ）から動画 ID を抽出し、yt-dlp で取得
- **タイトル・サムネイル・メタデータ** — ファイル名に日付・タイトル・動画 ID を付け、サムネイル画像と `info.json` / 説明文を保存。動画ファイルにもメタデータとサムネイルを埋め込む
- **既存動画の自動補修** — 取得後に統合状態を確認し、未統合の動画へメタデータとサムネイルを後付け
- **設定ファイルで管理** — 対象チャンネルや Wayback のスナップショットは TOML に追記するだけ。CLI からも追加可能
- **エラー耐性** — 取得できない動画があってもスキップして処理を継続
- **再実行に強い** — `archive.txt` により取得済みの動画をスキップ

## ディレクトリ構成

```text
.
├── archive.toml                    # 取得対象チャンネルと Wayback スナップショットの設定
├── pyproject.toml
├── LICENSE                         # MIT ライセンス
├── uv.lock
├── src/
│   └── deleted_channel_archiver/
│       ├── __init__.py
│       ├── __main__.py             # python -m から実行するための入口
│       ├── cli.py                  # サブコマンドの定義
│       ├── common.py               # 共通の yt-dlp 設定
│       ├── config.py               # 設定ファイルの読み書き
│       ├── channels.py             # 現行チャンネルの取得
│       ├── wayback.py              # Wayback Machine からの抽出・取得
│       └── metadata.py             # サムネイル・メタデータの統合処理
└── downloads/                      # 取得した動画（生成物・git 管理外）
```

## 必要環境

- Python 3.12 以上
- [uv](https://docs.astral.sh/uv/)
- `ffmpeg`（映像と音声の結合に使用）
- JavaScript ランタイム（`deno` / `node` / `bun` のいずれか。ライブ YouTube 取得時に推奨）

## インストール

PyPI からインストールする場合:

```bash
uv tool install deleted-channel-archiver
# または
pipx install deleted-channel-archiver
# または
pip install deleted-channel-archiver
```

開発用にリポジトリを取得する場合:

```bash
git clone https://github.com/vbe-robotron/deleted-channel-archiver.git
cd deleted-channel-archiver
uv sync
```

以下のコマンド例は、開発環境では `uv run deleted-channel-archiver ...`、PyPI からインストールした場合は `deleted-channel-archiver ...` として実行できます。

## 使い方

### 設定

`archive.toml` に取得対象を登録します。現行チャンネルは `[[channels]]`、Wayback Machine のスナップショットは `[[snapshots]]` に追記します。

```toml
[download]
dir = "downloads"

[[channels]]
name = "example"
url = "https://www.youtube.com/@example"

[[snapshots]]
timestamp = "20171009152843"
url = "https://www.youtube.com/channel/UCxxxxxxxxxxxxxxxxxxxxxx"
```

`timestamp` は Wayback の URL（`https://web.archive.org/web/<timestamp>/<url>`）から取得できます。同じチャンネルの複数のスナップショットを登録すると、より多くの動画 ID を拾えます。

### 1. 現行チャンネルを取得する

```bash
# 登録チャンネルを確認
uv run deleted-channel-archiver channels --list

# すべて取得
uv run deleted-channel-archiver channels

# 特定チャンネルだけ / 件数を制限
uv run deleted-channel-archiver channels --only example --limit 10

# 保存先を変更
uv run deleted-channel-archiver channels --download-dir /path/to/archive

# 設定ファイルにチャンネルを追記
uv run deleted-channel-archiver channels --add "https://www.youtube.com/@newchannel"
```

取得した動画は `downloads/<チャンネル名>/` に `日付 - タイトル [動画ID].mp4` の形式で保存されます。同じ場所にサムネイル画像（`.jpg`）、メタデータ（`.info.json`）、説明文（`.description`）が出力され、動画ファイルにもタイトル・説明・サムネイルが埋め込まれます。取得済みの管理は同ディレクトリの `archive.txt` で行います。

### 2. Wayback Machine から削除済みチャンネルを取得する

`archive.toml` の `[[snapshots]]` に、取得したい Wayback のスナップショットを記述します。

```bash
# 動画 ID の抽出のみ
uv run deleted-channel-archiver wayback

# 抽出した動画を Wayback Machine 経由で取得
uv run deleted-channel-archiver wayback --download

# 件数を制限 / 保存先を変更
uv run deleted-channel-archiver wayback --download --limit 5 --download-dir downloads_wayback
```

### 3. 既存の動画をまとめて統合する

過去に取得した動画や、サムネイル・メタデータが未統合の動画をまとめて処理します。取得処理の実行後にも自動で走ります。

```bash
# downloads/ 以下を再帰的に確認して統合
uv run deleted-channel-archiver integrate

# 統合済みの動画にも再適用
uv run deleted-channel-archiver integrate --force
```

`--config` で別の設定ファイルを指定できます。また、`uv run python -m deleted_channel_archiver` でも同じコマンドを実行できます。

## 注意事項

- Wayback Machine は HTTP/1.1 のリクエストをボット判定して `429 Too Many Requests` を返すことがあります。本ツールは HTTP/2（`httpx[http2]`）と指数バックオフ付きリトライで対応しています。
- Wayback にアーカイブされていない動画は取得できません。その場合はスキップされます。
- 動画の取得・保存は各サービスの利用規約および著作権を尊重し、個人利用の範囲で行ってください。
- `downloads/` は `.gitignore` 対象です。大量のメディアをリポジトリに含めないよう注意してください。
- 既に `archive.txt` に記録されている動画は再取得されません。既存動画のメタデータ・サムネイルは `uv run deleted-channel-archiver integrate` で後付けできます。

## ライセンス

このリポジトリは [MIT ライセンス](LICENSE) の下で公開されています。
