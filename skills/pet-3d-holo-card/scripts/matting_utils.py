#!/usr/bin/env python3
"""
Deterministic pixel utility toolbox for `pet-3d-holo-card`.

Boundary rule (NB3-First Semantic Isolation):
  - All semantic layer splitting (per-pet isolation, occluded fur completion, 1:1 tangent-space
    normal maps, multi-frame poses, 4-corner break-frame mounts) is performed by Nano Banana 3.
  - This CLI handles ONLY lossless deterministic RGB -> RGBA alpha conversion, despill,
    smooth edge-tapered pillowy body depth generation, grounded contact shadows,
    sub-pixel registration audit (phaseCorrelate), 200% dark/light audit sheets, and WebP packing.

Subcommands:
  key-green    Convert an NB3 #00FF00 chroma-green isolated pet to fringe-free RGBA PNG
  key-black    Convert an NB3 #000000 black-screen pet/architecture/corner frame to RGBA PNG
  depth-dome   Build an edge-tapered pillowy body relief depth map from an RGBA pet cutout
  shadow       Build a grounded soft ambient-occlusion contact shadow from an RGBA pet cutout
  align-check  Measure sub-pixel (dx, dy) drift between two aligned layers via phaseCorrelate
  audit-sheet  Render a 200% dark/cream dual-background cutout inspection sheet
  webp-pack    Convert PNG/JPG assets in a directory to compact WebP (q=92) for fast web demos
"""

from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage


def key_green(src: Path, dst: Path, size: tuple[int, int] | None = None) -> None:
    """Lossless green-screen alpha matting with surgical G <= max(R, B) despill and inward fur bleed."""
    im = Image.open(src).convert("RGB")
    if size:
        im = im.resize(size, Image.LANCZOS)
    arr = np.asarray(im, dtype=np.float32) / 255.0
    h, w = arr.shape[:2]
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    rb_max = np.maximum(r, b)
    greenness = g - rb_max

    bg_prob = np.clip((greenness - 0.10) / 0.28, 0.0, 1.0)
    alpha = 1.0 - bg_prob
    alpha = alpha * alpha * (3.0 - 2.0 * alpha)

    solid = ndimage.binary_fill_holes(alpha > 0.50)
    lbl, n = ndimage.label(solid)
    if n > 0:
        main_comp = lbl == (1 + int(np.argmax([(lbl == k).sum() for k in range(1, n + 1)])))
        near = ndimage.binary_dilation(main_comp, iterations=10)
        alpha = np.where(near, alpha, 0.0)
        alpha = np.where(main_comp, np.maximum(alpha, 0.98), alpha)

    rgb = arr.copy()
    rgb[..., 1] = np.minimum(rgb[..., 1], rb_max + 0.015)
    pure_fg = (alpha >= 0.92) & (greenness < 0.05)
    if pure_fg.any():
        _, idx = ndimage.distance_transform_edt(~pure_fg, return_indices=True)
        bleed = rgb[idx[0], idx[1]]
        weight = np.clip(1.0 - alpha / 0.92, 0.0, 1.0) * (alpha > 0.01)
        rgb = rgb * (1.0 - weight[..., None]) + bleed * weight[..., None]

    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[..., :3] = np.clip(rgb * 255.0, 0, 255).astype(np.uint8)
    rgba[..., 3] = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)
    dst.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgba, mode="RGBA").save(dst)


def key_black(
    src: Path,
    dst: Path,
    bg_thresh: float = 0.115,
    arch_thresh: float = 0.065,
    pet_mode: bool = False,
    size: tuple[int, int] | None = None,
) -> None:
    """Flood-fill #000000 black keying (preserves dark interior rock/metal crevices & white fur whiskers)."""
    im = Image.open(src).convert("RGB")
    if size:
        im = im.resize(size, Image.LANCZOS)
    arr = np.asarray(im, dtype=np.float32) / 255.0
    h, w = arr.shape[:2]
    mx = arr.max(axis=2)

    if pet_mode:
        alpha = np.clip((mx - 0.045) / 0.16, 0.0, 1.0)
        alpha = alpha * alpha * (3.0 - 2.0 * alpha)
        solid = ndimage.binary_fill_holes(alpha > 0.45)
        lbl, n = ndimage.label(solid)
        if n > 0:
            main_comp = lbl == (1 + int(np.argmax([(lbl == k).sum() for k in range(1, n + 1)])))
            near = ndimage.binary_dilation(main_comp, iterations=10)
            alpha = np.where(near, alpha, 0.0)
            alpha = np.where(main_comp, np.maximum(alpha, 0.98), alpha)
        pure_fg = alpha >= 0.90
        rgb = arr.copy()
        if pure_fg.any():
            _, idx = ndimage.distance_transform_edt(~pure_fg, return_indices=True)
            bleed = arr[idx[0], idx[1]]
            weight = np.clip(1.0 - alpha / 0.90, 0.0, 1.0) * (alpha > 0.01)
            rgb = rgb * (1.0 - weight[..., None]) + bleed * weight[..., None]
    else:
        dark_outer = (mx < bg_thresh).astype(np.uint8)
        lbl, _ = ndimage.label(dark_outer)
        border_labels = set()
        border_labels.update(np.unique(lbl[0, :]).tolist())
        border_labels.update(np.unique(lbl[-1, :]).tolist())
        border_labels.update(np.unique(lbl[:, 0]).tolist())
        border_labels.update(np.unique(lbl[:, -1]).tolist())
        border_labels.discard(0)
        is_bg = np.isin(lbl, list(border_labels))

        pure_black_holes = (mx < arch_thresh) & (~is_bg)
        hlbl, hn = ndimage.label(pure_black_holes)
        for k in range(1, hn + 1):
            comp = hlbl == k
            if comp.sum() >= 38:
                is_bg |= comp

        fg_bin = ~is_bg
        flbl, fn = ndimage.label(fg_bin)
        for k in range(1, fn + 1):
            comp = flbl == k
            if comp.sum() < 16:
                fg_bin[comp] = False

        dist_in = ndimage.distance_transform_edt(fg_bin)
        dist_out = ndimage.distance_transform_edt(~fg_bin)
        sdf = dist_in - dist_out
        alpha = np.clip((sdf + 0.55) / 1.15, 0.0, 1.0)
        fringe = (sdf >= -1.2) & (sdf <= 1.2)
        lum_alpha = np.clip((mx - 0.02) / 0.14, 0.0, 1.0)
        alpha = np.where(fringe, np.minimum(alpha, lum_alpha), alpha)

        pure_fg = (dist_in >= 2.2) & (alpha >= 0.92)
        rgb = arr.copy()
        if pure_fg.any():
            _, idx = ndimage.distance_transform_edt(~pure_fg, return_indices=True)
            bleed = arr[idx[0], idx[1]]
            weight = np.clip(1.0 - dist_in / 2.6, 0.0, 1.0) * (alpha > 0.01)
            rgb = rgb * (1.0 - weight[..., None]) + bleed * weight[..., None]

    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[..., :3] = np.clip(rgb * 255.0, 0, 255).astype(np.uint8)
    rgba[..., 3] = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)
    dst.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgba, mode="RGBA").save(dst)


def build_depth_dome(src_rgba: Path, dst: Path) -> None:
    """Edge-tapered pillowy body relief depth map (outer 4px locked to 0.0 -> zero ear/tail stretch)."""
    a = np.asarray(Image.open(src_rgba).convert("RGBA"))[..., 3] > 127
    dist = ndimage.distance_transform_edt(a).astype(np.float32)
    if dist.max() < 1e-3:
        Image.new("L", (a.shape[1], a.shape[0]), 0).save(dst)
        return
    norm = np.clip(dist / max(dist.max() * 0.85, 1.0), 0.0, 1.0)
    dome = np.sin(norm * (np.pi * 0.5)) ** 0.85
    dome = cv2.GaussianBlur(dome, (0, 0), 11.0)
    dome *= np.clip((dist - 4.0) / 14.0, 0.0, 1.0)
    dst.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(dome * 255.0, 0, 255).astype(np.uint8), mode="L").save(dst)


def build_contact_shadow(src_rgba: Path, dst: Path, shift_y: float = 12.0, shift_x: float = 8.0) -> None:
    """Soft ambient-occlusion contact shadow grounded beneath an RGBA pet cutout."""
    a = (np.asarray(Image.open(src_rgba).convert("RGBA"))[..., 3] > 127).astype(np.float32)
    shifted = ndimage.shift(a, shift=(shift_y, shift_x), order=1, mode="constant", cval=0.0)
    sh = np.clip(cv2.GaussianBlur(shifted, (0, 0), 16.0) * 0.72, 0.0, 0.78)
    rgba = np.zeros((*a.shape, 4), dtype=np.uint8)
    rgba[..., 0], rgba[..., 1], rgba[..., 2] = 10, 10, 20
    rgba[..., 3] = np.clip(sh * 255.0, 0, 255).astype(np.uint8)
    dst.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgba, mode="RGBA").save(dst)


def align_check(ref_path: Path, target_path: Path) -> None:
    """Verify sub-pixel shift between two supposedly 1:1 pixel-locked NB3 layers."""
    a = cv2.cvtColor(np.asarray(Image.open(ref_path).convert("RGB")), cv2.COLOR_RGB2GRAY).astype(np.float32)
    b_im = Image.open(target_path).convert("RGB").resize((a.shape[1], a.shape[0]), Image.LANCZOS)
    b = cv2.cvtColor(np.asarray(b_im), cv2.COLOR_RGB2GRAY).astype(np.float32)
    (dx, dy), resp = cv2.phaseCorrelate(b, a)
    print(f"dx={dx:+.3f}px dy={dy:+.3f}px response={resp:.4f} status={'OK' if max(abs(dx), abs(dy)) < 1.0 else 'DRIFT'}")


def audit_sheet(inputs: list[Path], dst: Path) -> None:
    """Render side-by-side cutouts over BOTH dark obsidian and warm cream for ruthless edge inspection."""
    tw, th, pad = 360, 480, 12
    cols = len(inputs)
    out = Image.new("RGB", (cols * tw + (cols + 1) * pad, 2 * th + 3 * pad), (10, 10, 14))
    draw = ImageDraw.Draw(out)
    bgs = [(18, 16, 30), (246, 228, 200)]
    for r, bg in enumerate(bgs):
        for c, p in enumerate(inputs):
            im = Image.open(p).convert("RGBA").resize((tw, th), Image.LANCZOS)
            tile = Image.new("RGBA", (tw, th), (*bg, 255))
            tile.alpha_composite(im)
            x, y = pad + c * (tw + pad), pad + r * (th + pad)
            out.paste(tile.convert("RGB"), (x, y))
            draw.text((x + 8, y + 6), f"{p.name} ({'DARK' if r == 0 else 'CREAM'})", fill=(255, 224, 130) if r == 0 else (30, 22, 18))
    dst.parent.mkdir(parents=True, exist_ok=True)
    out.save(dst, quality=94)


def webp_pack(src_dir: Path, dst_dir: Path, quality: int = 92) -> None:
    """Convert PNG/JPG card assets into compact lossless-feel WebP for instant online playability."""
    dst_dir.mkdir(parents=True, exist_ok=True)
    total_in, total_out = 0, 0
    for p in sorted(src_dir.iterdir()):
        if p.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
            continue
        total_in += p.stat().st_size
        im = Image.open(p)
        out_p = dst_dir / f"{p.stem}.webp"
        im.save(out_p, format="WEBP", quality=quality, method=6)
        total_out += out_p.stat().st_size
    print(f"Packed {src_dir} -> {dst_dir}: {total_in / 1e6:.2f}MB -> {total_out / 1e6:.2f}MB")


def parse_size(s: str | None) -> tuple[int, int] | None:
    if not s:
        return None
    w, h = s.lower().split("x")
    return int(w), int(h)


def main() -> None:
    parser = argparse.ArgumentParser(description="Deterministic matting & audit CLI for pet-3d-holo-card")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_g = sub.add_parser("key-green")
    p_g.add_argument("src", type=Path)
    p_g.add_argument("dst", type=Path)
    p_g.add_argument("--size", help="Optional WxH resize, e.g. 864x1152")

    p_b = sub.add_parser("key-black")
    p_b.add_argument("src", type=Path)
    p_b.add_argument("dst", type=Path)
    p_b.add_argument("--bg-thresh", type=float, default=0.115)
    p_b.add_argument("--arch-thresh", type=float, default=0.065)
    p_b.add_argument("--pet", action="store_true", help="Soft-fur mode for white/light pets on #000000")
    p_b.add_argument("--size", help="Optional WxH resize, e.g. 864x1152")

    p_d = sub.add_parser("depth-dome")
    p_d.add_argument("src", type=Path)
    p_d.add_argument("dst", type=Path)

    p_s = sub.add_parser("shadow")
    p_s.add_argument("src", type=Path)
    p_s.add_argument("dst", type=Path)

    p_a = sub.add_parser("align-check")
    p_a.add_argument("ref", type=Path)
    p_a.add_argument("target", type=Path)

    p_au = sub.add_parser("audit-sheet")
    p_au.add_argument("inputs", type=Path, nargs="+")
    p_au.add_argument("-o", "--output", type=Path, required=True)

    p_w = sub.add_parser("webp-pack")
    p_w.add_argument("src_dir", type=Path)
    p_w.add_argument("dst_dir", type=Path)
    p_w.add_argument("--quality", type=int, default=92)

    args = parser.parse_args()
    if args.cmd == "key-green":
        key_green(args.src, args.dst, parse_size(args.size))
    elif args.cmd == "key-black":
        key_black(args.src, args.dst, args.bg_thresh, args.arch_thresh, args.pet, parse_size(args.size))
    elif args.cmd == "depth-dome":
        build_depth_dome(args.src, args.dst)
    elif args.cmd == "shadow":
        build_contact_shadow(args.src, args.dst)
    elif args.cmd == "align-check":
        align_check(args.ref, args.target)
    elif args.cmd == "audit-sheet":
        audit_sheet(args.inputs, args.output)
    elif args.cmd == "webp-pack":
        webp_pack(args.src_dir, args.dst_dir, args.quality)


if __name__ == "__main__":
    main()
