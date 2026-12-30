# -*- coding: utf-8 -*-
"""Warm the local OCR cache for the supplied screenshot set. No inbox changes, no Sheet writes."""
from __future__ import annotations

import argparse
import glob
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import ENGINE_NAME, ROOT, ensure_dirs  # noqa: E402
from ocr_engine import read_image, sha256_file  # noqa: E402


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--source",
        default=str(ROOT / "Source" / "2026-10-07_Screenshot"),
        help="folder of source screenshots",
    )
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()
    ensure_dirs()
    files = sorted(glob.glob(str(Path(args.source) / "*.jpg")))
    files += sorted(glob.glob(str(Path(args.source) / "*.jpeg")))
    files += sorted(glob.glob(str(Path(args.source) / "*.png")))
    if args.limit:
        files = files[: args.limit]
    if not files:
        print("ไม่พบภาพใน", args.source)
        return 1
    print("OCR cache warm: %d ภาพ · %s" % (len(files), ENGINE_NAME), flush=True)
    started = time.time()
    cached = 0
    for index, path in enumerate(files, 1):
        before = time.time()
        doc = read_image(path)
        if doc.get("seconds") == 0 or before - started < 0:
            cached += 1
        print(
            "[%3d/%3d] %s  lines=%d  %.2fs"
            % (index, len(files), Path(path).name, len(doc.get("lines", [])), time.time() - before),
            flush=True,
        )
    print("เสร็จ %.1fs · cache: %d ภาพ" % (time.time() - started, len(files)), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
