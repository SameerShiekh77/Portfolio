#!/usr/bin/env python3
"""
Drop images into public/images/** (e.g. public/images/journey/), then run:

    python services/imageOptimizer.py

What it does:
  1. Converts every png / jpg / jpeg / jfif / bmp / tif / tiff / gif / avif to .webp
     and DELETES the original once the .webp is safely written.
  2. Fixes phone-photo rotation (EXIF) and downsizes anything wider/taller than --max px.
  3. Gives converted files and everything in the journey folder web-safe names
     (lowercase, spaces -> hyphens). Other existing .webp files are never renamed,
     because other parts of the site reference them by name.
  4. Rewrites data/journey.generated.json (src, width, height, alt) which the
     "The road so far." gallery reads. Order = alphabetical by filename, so prefix
     names with 01-, 02-... to control the order.

Requires:  pip install pillow
Options:   --quality 82   --max 1920   --dir public/images   --dry-run
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

try:
    from PIL import Image, ImageOps
except ImportError:
    sys.exit("Pillow is missing. Install it with:  pip install pillow")

ROOT = Path(__file__).resolve().parent.parent
CONVERTIBLE = {".png", ".jpg", ".jpeg", ".jfif", ".bmp", ".tif", ".tiff", ".gif", ".avif"}
JOURNEY_DIR = ROOT / "public" / "images" / "journey"
MANIFEST = ROOT / "data" / "journey.generated.json"


def slugify(stem: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", stem).strip("-").lower()
    return s or "image"


def unique_path(path: Path) -> Path:
    if not path.exists():
        return path
    n = 2
    while path.with_stem(f"{path.stem}-{n}").exists():
        n += 1
    return path.with_stem(f"{path.stem}-{n}")


def save_webp(src: Path, dst: Path, quality: int, max_px: int) -> tuple[int, int]:
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im)  # bake in phone rotation
        has_alpha = im.mode in ("RGBA", "LA") or "transparency" in im.info
        im = im.convert("RGBA" if has_alpha else "RGB")
        im.thumbnail((max_px, max_px), Image.LANCZOS)  # only ever shrinks
        im.save(dst, "WEBP", quality=quality, method=6)
        return im.size


def alt_from(stem: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[-_]+", " ", stem)).strip().capitalize()


def main() -> None:
    ap = argparse.ArgumentParser(description="Convert images to WebP and rebuild the journey manifest.")
    ap.add_argument("--dir", default="public/images", help="folder to scan (default: public/images)")
    ap.add_argument("--quality", type=int, default=82)
    ap.add_argument("--max", type=int, default=1920, help="longest side in px (default 1920)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    base = (ROOT / args.dir).resolve()
    if not base.is_dir():
        sys.exit(f"Folder not found: {base}")

    converted = failed = saved = 0
    for f in sorted(p for p in base.rglob("*") if p.is_file() and p.suffix.lower() in CONVERTIBLE):
        dst = unique_path(f.with_name(slugify(f.stem) + ".webp"))
        if args.dry_run:
            print(f"[dry-run] {f.relative_to(base)} -> {dst.name}")
            continue
        try:
            before = f.stat().st_size
            save_webp(f, dst, args.quality, args.max)
            after = dst.stat().st_size
            f.unlink()
            converted += 1
            saved += before - after
            print(f"OK   {f.name}  ->  {dst.name}  ({before // 1024} KB -> {after // 1024} KB)")
        except Exception as e:  # keep the original if anything went wrong
            failed += 1
            dst.unlink(missing_ok=True)
            print(f"FAIL {f.name}: {e}")

    # Journey folder: normalise names of existing .webp files too, and shrink oversized ones.
    entries = []
    if JOURNEY_DIR.is_dir() and not args.dry_run:
        for f in sorted(JOURNEY_DIR.glob("*.webp"), key=lambda p: p.name.lower()):
            with Image.open(f) as im:
                w, h = im.size
            if max(w, h) > args.max:
                tmp = f.with_name(f.stem + ".tmp.webp")
                save_webp(f, tmp, args.quality, args.max)
                tmp.replace(f)
                print(f"RESIZED {f.name}")
            clean = slugify(f.stem) + ".webp"
            if f.name != clean:
                target = unique_path(f.with_name(clean))
                f.rename(target)
                f = target
            with Image.open(f) as im:
                w, h = im.size
            entries.append({"src": f"/images/journey/{f.name}", "width": w, "height": h, "alt": alt_from(f.stem)})
        entries.sort(key=lambda e: e["src"])
        MANIFEST.parent.mkdir(parents=True, exist_ok=True)
        MANIFEST.write_text(json.dumps(entries, indent=2) + "\n", encoding="utf8")
        print(f"\nManifest: {MANIFEST.relative_to(ROOT)} ({len(entries)} journey images)")

    print(f"\nConverted {converted}, failed {failed}, saved {saved // 1024} KB")


if __name__ == "__main__":
    main()
