#!/usr/bin/env python3
"""
生成 / 更新 clicker-scripts/manifest.json 与 app/version.json，供「PMEX 拍轴助手 v2.1.0+」
一键同步云端脚本 & App 在线自动更新。

用法：
  # 同步全部脚本 + 发布最新 APK + 重建 manifest.json & app/version.json：
  py clicker-scripts/build_manifest.py --sync --publish-apk --changelog "更新日志..."
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import re
import shutil
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = Path(__file__).resolve().parent
LOCAL_APP_SCRIPTS_DIR = ROOT_DIR / "pmex-clicker" / "scripts"
MANIFEST_PATH = SCRIPTS_DIR / "manifest.json"
ANDROID_MANIFEST_PATH = ROOT_DIR / "pmex-clicker" / "app" / "src" / "main" / "AndroidManifest.xml"
DIST_DIR = ROOT_DIR / "pmex-clicker" / "dist"
APP_OUT_DIR = SCRIPTS_DIR / "app"
APP_APK_NAME = "PMEXAxisClicker-latest.apk"
TZ_CN = datetime.timezone(datetime.timedelta(hours=8))


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def format_mtime_iso(path: Path) -> str:
    dt = datetime.datetime.fromtimestamp(path.stat().st_mtime, tz=TZ_CN)
    return dt.replace(microsecond=0).isoformat()


def to_lf_bytes(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


def sync_from_app_scripts() -> list[str]:
    copied: list[str] = []
    if not LOCAL_APP_SCRIPTS_DIR.is_dir():
        return copied
    for src in sorted(LOCAL_APP_SCRIPTS_DIR.glob("*.json")):
        dst = SCRIPTS_DIR / src.name
        src_bytes = to_lf_bytes(src.read_bytes())
        if not dst.exists() or dst.read_bytes() != src_bytes:
            dst.write_bytes(src_bytes)
            copied.append(src.name)
    return copied


def read_android_version() -> tuple[int, str]:
    txt = ANDROID_MANIFEST_PATH.read_text("utf-8")
    m_code = re.search(r'android:versionCode="(\d+)"', txt)
    m_name = re.search(r'android:versionName="([^"]+)"', txt)
    if not m_code or not m_name:
        raise RuntimeError(f"Could not parse versionCode/versionName from {ANDROID_MANIFEST_PATH}")
    return int(m_code.group(1)), m_name.group(1).strip()


def publish_apk(apk_path: Path | None, changelog: str) -> dict:
    vc, vn = read_android_version()
    if apk_path is None:
        cands = [
            DIST_DIR / f"PMEXAxisClicker-v{vn}.apk",
            DIST_DIR / "PMEXAxisClicker-v1.0.apk",
        ]
        apk_path = next((p for p in cands if p.exists()), None)
    if apk_path is None or not apk_path.exists():
        raise FileNotFoundError(f"Built APK not found in {DIST_DIR}")

    APP_OUT_DIR.mkdir(parents=True, exist_ok=True)
    dst_apk = APP_OUT_DIR / APP_APK_NAME
    apk_bytes = apk_path.read_bytes()
    dst_apk.write_bytes(apk_bytes)

    now_iso = datetime.datetime.now(tz=TZ_CN).replace(microsecond=0).isoformat()
    ver_obj = {
        "versionCode": vc,
        "versionName": vn,
        "apkFile": f"app/{APP_APK_NAME}",
        "sizeBytes": len(apk_bytes),
        "sha256": sha256_bytes(apk_bytes),
        "updatedAt": now_iso,
        "changelog": changelog.strip(),
    }
    ver_path = APP_OUT_DIR / "version.json"
    ver_path.write_text(json.dumps(ver_obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"[apk] Published {dst_apk} ({len(apk_bytes)} bytes) & {ver_path} (v{vn}, code={vc})")
    return ver_obj


def build_manifest() -> dict:
    entries = []
    for jf in sorted(SCRIPTS_DIR.glob("*.json")):
        if jf.name.lower() == "manifest.json":
            continue
        raw_bytes = to_lf_bytes(jf.read_bytes())
        if jf.read_bytes() != raw_bytes:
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
    parser = argparse.ArgumentParser(description="Rebuild clicker-scripts/manifest.json & app/version.json")
    parser.add_argument("--sync", action="store_true", help="Copy *.json scripts from pmex-clicker/scripts/")
    parser.add_argument("--publish-apk", action="store_true", help="Copy built APK to app/ and update app/version.json")
    parser.add_argument("--apk", type=str, default="", help="Optional explicit APK path")
    parser.add_argument("--changelog", type=str, default="", help="Update changelog text for app/version.json")
    args = parser.parse_args()

    if args.sync:
        copied = sync_from_app_scripts()
        if copied:
            print(f"[sync] Copied {len(copied)} script(s): {', '.join(copied)}")
        else:
            print("[sync] All scripts already up to date with pmex-clicker/scripts/")

    manifest = build_manifest()
    MANIFEST_PATH.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"[ok] Wrote {MANIFEST_PATH} ({len(manifest['scripts'])} scripts)")

    if args.publish_apk:
        apk_p = Path(args.apk) if args.apk else None
        publish_apk(apk_p, args.changelog)


if __name__ == "__main__":
    main()
