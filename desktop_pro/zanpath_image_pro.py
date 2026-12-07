"""Zanpath Batch Image & Watermark Studio Pro — Windows Desktop GUI & CLI Batch Engine.

Built for Shopify, Amazon, Etsy sellers and agencies:
- Recursively batch compress & convert 1,000+ images (WebP / JPEG / PNG / AVIF)
- Resize to platform max widths (Shopify 1600px / Amazon 2000px / Etsy 1500px)
- Apply corner or tiled brand text watermarks
- Bulk SEO rename with sequential numbering (e.g. summer-dress-001.webp)
- Export CSV batch savings audit report
"""

from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", (text or "image").lower()).strip("-")
    return s or "image"


def apply_text_watermark(img: Image.Image, text: str, opacity: float = 0.35, tiled: bool = False) -> Image.Image:
    if not text.strip():
        return img
    base = img.convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    font = ImageFont.load_default()
    alpha = max(15, min(255, int(opacity * 255)))
    fill = (255, 255, 255, alpha)
    shadow = (12, 45, 72, alpha)
    w, h = base.size
    if tiled:
        step_x = max(180, w // 4)
        step_y = max(120, h // 4)
        for y in range(20, h, step_y):
            for x in range(20, w, step_x):
                draw.text((x + 1, y + 1), text, fill=shadow, font=font)
                draw.text((x, y), text, fill=fill, font=font)
    else:
        x, y = max(16, w - len(text) * 8 - 24), max(16, h - 30)
        draw.text((x + 1, y + 1), text, fill=shadow, font=font)
        draw.text((x, y), text, fill=fill, font=font)
    return Image.alpha_composite(base, overlay)


def batch_process_folder(
    input_dir: Path,
    output_dir: Path,
    fmt: str = "webp",
    quality: int = 82,
    max_width: int = 1600,
    watermark: str = "",
    tiled: bool = False,
    prefix: str = "product",
    start_num: int = 1,
) -> list[dict[str, object]]:
    output_dir.mkdir(parents=True, exist_ok=True)
    fmt_clean = fmt.lower().lstrip(".")
    pil_fmt = {"webp": "WEBP", "jpg": "JPEG", "jpeg": "JPEG", "png": "PNG", "avif": "AVIF"}.get(fmt_clean, "WEBP")
    ext = "jpg" if pil_fmt == "JPEG" else fmt_clean
    pref = slugify(prefix)

    files = sorted(p for p in input_dir.rglob("*") if p.suffix.lower() in IMAGE_EXTS)
    rows: list[dict[str, object]] = []
    for idx, src in enumerate(files, start=start_num):
        before = src.stat().st_size
        im = Image.open(src)
        if max_width > 0 and im.width > max_width:
            new_h = max(1, int(im.height * (max_width / im.width)))
            im = im.resize((max_width, new_h), Image.Resampling.LANCZOS)
        if watermark:
            im = apply_text_watermark(im, watermark, opacity=0.45, tiled=tiled)
        if pil_fmt == "JPEG":
            im = im.convert("RGB")
        out_name = f"{pref}-{idx:03d}.{ext}"
        dest = output_dir / out_name
        save_kw = {"quality": quality} if pil_fmt in ("WEBP", "JPEG", "AVIF") else {"optimize": True}
        im.save(dest, format=pil_fmt, **save_kw)
        after = dest.stat().st_size
        saved_pct = round(max(0.0, (1.0 - after / max(before, 1)) * 100.0), 1)
        rows.append({"source": src.name, "output": out_name, "before_bytes": before, "after_bytes": after, "saved_pct": saved_pct})

    report = output_dir / "batch_image_report.csv"
    with report.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["source", "output", "before_bytes", "after_bytes", "saved_pct"])
        w.writeheader()
        w.writerows(rows)
    return rows


def launch_gui() -> None:
    import tkinter as tk
    from tkinter import filedialog, messagebox

    root = tk.Tk()
    root.title("Zanpath Batch Image & Watermark Studio Pro")
    root.geometry("660x430")
    root.configure(bg="#e0f2fe")

    tk.Label(root, text="Zanpath Batch Image & Watermark Studio Pro", font=("Segoe UI", 15, "bold"), bg="#e0f2fe", fg="#0c2d48").pack(pady=(16, 4))
    tk.Label(root, text="Shopify · Amazon · Etsy Bulk WebP/JPG Compression, Brand Watermarks & SEO Renaming", font=("Segoe UI", 9), bg="#e0f2fe", fg="#3d6480").pack(pady=(0, 12))

    box = tk.Frame(root, bg="#ffffff", bd=1, relief="solid", padx=18, pady=16)
    box.pack(padx=24, fill="both", expand=True)

    wm_var = tk.StringVar(value="© MyStore.com")
    pref_var = tk.StringVar(value="product-photo")
    fmt_var = tk.StringVar(value="webp")
    mw_var = tk.IntVar(value=1600)
    tiled_var = tk.BooleanVar(value=False)

    for lbl, var in [("Brand Watermark Text:", wm_var), ("SEO Filename Prefix:", pref_var), ("Format (webp / jpg / png):", fmt_var), ("Max Width (px):", mw_var)]:
        r = tk.Frame(box, bg="#ffffff")
        r.pack(fill="x", pady=5)
        tk.Label(r, text=lbl, width=24, anchor="w", bg="#ffffff", fg="#0c2d48", font=("Segoe UI", 10, "bold")).pack(side="left")
        tk.Entry(r, textvariable=var, font=("Segoe UI", 10)).pack(side="left", fill="x", expand=True)

    tk.Checkbutton(box, text="Use Diagonal Tiled Anti-Theft Watermark", variable=tiled_var, bg="#ffffff", fg="#0c2d48").pack(anchor="w", pady=6)

    def run_folder() -> None:
        src = filedialog.askdirectory(title="Select Product Photos Folder")
        if not src:
            return
        dst = filedialog.askdirectory(title="Select Output Folder")
        if not dst:
            return
        rows = batch_process_folder(Path(src), Path(dst), fmt=fmt_var.get(), max_width=mw_var.get(), watermark=wm_var.get(), tiled=tiled_var.get(), prefix=pref_var.get())
        messagebox.showinfo("Complete", f"Processed {len(rows)} images! CSV report saved to {dst}/batch_image_report.csv")

    tk.Button(box, text="Select Folder & Batch Process All Images", command=run_folder, bg="#0284c7", fg="#ffffff", font=("Segoe UI", 11, "bold"), relief="flat", pady=10, cursor="hand2").pack(fill="x", pady=(12, 0))
    root.mainloop()


def main() -> None:
    ap = argparse.ArgumentParser(description="Zanpath Batch Image & Watermark Studio Pro")
    ap.add_argument("-i", "--input-dir")
    ap.add_argument("-o", "--output-dir")
    ap.add_argument("--format", default="webp")
    ap.add_argument("--quality", type=int, default=82)
    ap.add_argument("--max-width", type=int, default=1600)
    ap.add_argument("--watermark", default="")
    ap.add_argument("--tiled", action="store_true")
    ap.add_argument("--prefix", default="product")
    args = ap.parse_args()
    if not args.input_dir or not args.output_dir:
        launch_gui()
    else:
        rows = batch_process_folder(Path(args.input_dir), Path(args.output_dir), args.format, args.quality, args.max_width, args.watermark, args.tiled, args.prefix)
        print({"processed": len(rows)})


if __name__ == "__main__":
    main()
