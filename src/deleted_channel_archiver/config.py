import os
import tomllib

DEFAULT_CONFIG = "archive.toml"


def load_config(path):
    with open(path, "rb") as f:
        return tomllib.load(f)


def ensure_config(path):
    if os.path.exists(path):
        return
    with open(path, "w", encoding="utf-8") as f:
        f.write('[download]\ndir = "downloads"\n')
    print(f"設定ファイルを作成しました: {path}")


def resolve_download_dir(config, override=None):
    return override or config.get("download", {}).get("dir", "downloads")
