#!/usr/bin/env python3
"""
生成 / 更新根目录 manifest.json 索引文件，供「PMEX 拍轴助手 v1.5.0+」一键云端同步脚本。

用法：
  # 1. 从指定目录（如 pmex-clicker/scripts）复制最新 *.json 并重建 manifest.json：
  py build_manifest.py --from h:\\git\\pmex-public-axes\\pmex-clicker\\scripts

  # 2. 仅根据仓库根目录现有 *.json 重建 manifest.json：
  py build_manifest.py
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
MANIFEST_PATH = SCRIPTS_DIR / "manifest.json"
TZ_CN = datetime.timezone(datetime.timedelta(hours=8))


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def format_mtime_iso(path: Path) -> str:
    dt = datetime.datetime.fromtimestamp(path.stat().st_mtime, tz=TZ_CN)
    return dt.replace(microsecond=0).isoformat()


def to_lf_bytes(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def sync_from_dir(src_dir: Path) -> list[str]:
    copied: list[str] = []
    if not src_dir.is_dir():
        raise FileNotFoundError(f"Source directory not found: {src_dir}")
    for src in sorted(src_dir.glob("*.json")):
        if src.name.lower() == "manifest.json":
            continue
        dst = SCRIPTS_DIR / src.name
        src_bytes = to_lf_bytes(src.read_bytes())
        if not dst.exists() or dst.read_bytes() != src_bytes:
            dst.write_bytes(src_bytes)
            copied.append(src.name)
    return copied


def build_manifest() -> dict:
    entries = []
    for jf in sorted(SCRIPTS_DIR.glob("*.json")):
        if jf.name.lower() == "manifest.json":
            continue
        original_bytes = jf.read_bytes()
        raw_bytes = to_lf_bytes(original_bytes)
        if original_bytes != raw_bytes:
            jf.write_bytes(raw_bytes)
        text = raw_bytes.decode("utf-8")
        data = json.loads(text)
        if not isinstance(data, dict) or "steps" not in data:
            print(f"[skip] {jf.name} (not a Schema v1 clicker script)")
            continue

        steps = data.get("steps") or []
        taps_total = sum(len(st.get("taps") or []) for st in steps if isinstance(st, dict))
        res = data.get("resolution") or {}
        res_str = f"{res.get('width', 1200)}x{res.get('height', 2670)}"
        entries.append(
            {
                "id": str(data.get("id") or jf.stem),
                "name": str(data.get("name") or jf.stem),
                "stage": str(data.get("stage") or ""),
                "file": jf.name,
                "steps": len(steps),
                "taps": taps_total,
                "resolution": res_str,
                "gameSpeed": data.get("gameSpeed", 3),
                "sha256": sha256_bytes(raw_bytes),
                "updatedAt": format_mtime_iso(jf),
                "notes": str(data.get("notes") or "")[:160],
            }
        )

    now_iso = datetime.datetime.now(tz=TZ_CN).replace(microsecond=0).isoformat()
    return {
        "manifestVersion": 1,
        "repo": "sonic700/clicker-scripts",
        "branch": "main",
        "basePath": "",
        "updatedAt": now_iso,
        "scripts": entries,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Rebuild manifest.json for sonic700/clicker-scripts")
    parser.add_argument(
        "--from",
        dest="from_dir",
        type=Path,
        default=None,
        help="Copy updated *.json scripts from the given directory before rebuilding manifest",
    )
    args = parser.parse_args()

    if args.from_dir is not None:
        src_dir = args.from_dir.expanduser().resolve()
        copied = sync_from_dir(src_dir)
        if copied:
            print(f"[sync] Copied {len(copied)} script(s) from {src_dir}: {', '.join(copied)}")
        else:
            print(f"[sync] All scripts already up to date with {src_dir}")

    manifest = build_manifest()
    MANIFEST_PATH.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"[ok] Wrote {MANIFEST_PATH} ({len(manifest['scripts'])} scripts)")
    for item in manifest["scripts"]:
        print(f"  - {item['file']} | id={item['id']} | {item['steps']} steps | sha256={item['sha256'][:12]}...")


if __name__ == "__main__":
    main()
