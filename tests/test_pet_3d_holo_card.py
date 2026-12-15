#!/usr/bin/env python3
"""Offline unit, pixel, JS-engine, and contract tests for pet-3d-holo-card."""

from __future__ import annotations

import ast
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1] / "skills" / "pet-3d-holo-card"
SCRIPTS_DIR = SKILL_DIR / "scripts"
TEMPLATES_DIR = SKILL_DIR / "templates" / "binder-3d"
MATTING_SCRIPT = SCRIPTS_DIR / "matting_utils.py"

REQUIRED_SUBCOMMANDS = (
    "key-green",
    "key-black",
    "depth-dome",
    "shadow",
    "align-check",
    "audit-sheet",
    "webp-pack",
)

CV_DEPS = ("cv2", "numpy", "PIL", "scipy")
HAS_CV_STACK = all(importlib.util.find_spec(mod) is not None for mod in CV_DEPS)
NODE_BIN = shutil.which("node")

if HAS_CV_STACK:
    import numpy as np
    from PIL import Image

    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    import matting_utils


def run_cli(script: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run(
        [sys.executable, "-X", "utf8", str(script), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        check=False,
    )


class Pet3DHoloCardContractTests(unittest.TestCase):
    def test_skill_frontmatter_and_referenced_paths_exist(self) -> None:
        skill_text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(skill_text.startswith("---\n"))
        self.assertRegex(skill_text, r"(?m)^name:\s*pet-3d-holo-card\s*$")
        self.assertRegex(skill_text, r"(?m)^description:\s*.+$")

        for rel in (
            "references/prompt-architecture.md",
            "scripts/matting_utils.py",
            "templates/binder-3d/index.html",
            "templates/binder-3d/style.css",
            "templates/binder-3d/app.js",
            "templates/binder-3d/card2-webgl.js",
            "templates/binder-3d/card3-orbital-webgl.js",
            "templates/binder-3d/binder-config.example.json",
        ):
            self.assertTrue((SKILL_DIR / rel).is_file(), f"Missing required skill artifact: {rel}")

        prompt_doc = (SKILL_DIR / "references" / "prompt-architecture.md").read_text(encoding="utf-8")
        self.assertIn("#000000", prompt_doc)
        self.assertIn("#00FF00", prompt_doc)
        self.assertIn("#8080FF", prompt_doc)
        self.assertIn("1:1 PIXEL-LOCK", prompt_doc)

    def test_matting_script_parses_and_declares_all_subcommands(self) -> None:
        source = MATTING_SCRIPT.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(MATTING_SCRIPT))
        fn_names = {node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)}
        for expected_fn in (
            "key_green",
            "key_black",
            "build_depth_dome",
            "build_contact_shadow",
            "align_check",
            "audit_sheet",
            "webp_pack",
            "parse_size",
            "main",
        ):
            self.assertIn(expected_fn, fn_names)

        declared_subcmds = set(re.findall(r'sub\.add_parser\(["\']([^"\']+)["\']\)', source))
        self.assertEqual(declared_subcmds, set(REQUIRED_SUBCOMMANDS))

    def test_example_binder_config_schema(self) -> None:
        cfg = json.loads((TEMPLATES_DIR / "binder-config.example.json").read_text(encoding="utf-8"))
        self.assertIsInstance(cfg.get("title"), str)
        self.assertTrue(cfg["title"].strip())
        pages = cfg.get("pages")
        self.assertIsInstance(pages, list)
        self.assertGreaterEqual(len(pages), 1)

        seen_ids: set[str] = set()
        valid_engines = {"webgl-6layer", "webgl-orbital"}
        for page in pages:
            self.assertIsInstance(page.get("pageNumber"), int)
            self.assertIsInstance(page.get("label"), str)
            slots = page.get("slots")
            self.assertIsInstance(slots, list)
            self.assertEqual(len(slots), 4)
            for slot in slots:
                if slot is None:
                    continue
                self.assertIsInstance(slot, dict)
                card_id = slot["id"]
                self.assertNotIn(card_id, seen_ids)
                seen_ids.add(card_id)
                self.assertTrue(slot["name"].strip())
                self.assertIn(slot["engine"], valid_engines)
                self.assertTrue(slot["assetBase"].endswith("/"))
                self.assertTrue(slot["thumb"].endswith(".webp"))
                if slot["engine"] == "webgl-orbital":
                    self.assertIsInstance(slot.get("cats"), list)
                    self.assertGreaterEqual(len(slot["cats"]), 1)
                    self.assertGreater(float(slot.get("deckScale", 0)), 0.0)

        self.assertGreaterEqual(len(seen_ids), 3)

    @unittest.skipUnless(NODE_BIN, "node runtime is required for JS syntax checks")
    def test_binder_js_syntax_pass(self) -> None:
        for js_name in ("app.js", "card2-webgl.js", "card3-orbital-webgl.js"):
            check = subprocess.run(
                [NODE_BIN, "--check", str(TEMPLATES_DIR / js_name)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(check.returncode, 0, f"node --check failed for {js_name}: {check.stderr}")


@unittest.skipUnless(
    HAS_CV_STACK,
    "cv2, numpy, Pillow, and scipy are required to run pixel-processing tests for matting_utils.py",
)
class MattingUtilsPixelTests(unittest.TestCase):
    def test_parse_size(self) -> None:
        self.assertIsNone(matting_utils.parse_size(None))
        self.assertIsNone(matting_utils.parse_size(""))
        self.assertEqual(matting_utils.parse_size("864x1152"), (864, 1152))
        self.assertEqual(matting_utils.parse_size("640X480"), (640, 480))
        with self.assertRaises(ValueError):
            matting_utils.parse_size("not-a-size")

    def test_cli_help_and_invalid_subcommand(self) -> None:
        help_res = run_cli(MATTING_SCRIPT, "--help")
        self.assertEqual(help_res.returncode, 0, help_res.stderr)
        for cmd in REQUIRED_SUBCOMMANDS:
            self.assertIn(cmd, help_res.stdout)

        missing = run_cli(MATTING_SCRIPT)
        self.assertEqual(missing.returncode, 2)

        unknown = run_cli(MATTING_SCRIPT, "nonexistent-subcmd")
        self.assertEqual(unknown.returncode, 2)

    def test_key_green_despills_removes_detached_islands_and_resizes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "green.png"
            dst = root / "out" / "pet.png"

            # Pure #00FF00 background with a warm main subject, a greenish fringe pixel, and a far detached speck.
            arr = np.zeros((100, 100, 3), dtype=np.uint8)
            arr[..., 1] = 255
            arr[25:75, 25:75] = [210, 145, 95]  # main warm fur block
            arr[24, 30:70] = [140, 220, 110]    # green-spilled edge
            arr[4:10, 4:10] = [210, 145, 95]    # detached island >10px away
            Image.fromarray(arr, mode="RGB").save(src)

            matting_utils.key_green(src, dst)
            with Image.open(dst) as out_im:
                out = np.asarray(out_im)
            self.assertEqual(out.shape, (100, 100, 4))
            self.assertEqual(int(out[0, 95, 3]), 0)          # pure green bg keyed out
            self.assertGreaterEqual(int(out[50, 50, 3]), 250)  # solid interior preserved
            self.assertEqual(int(out[6, 6, 3]), 0)           # detached island dropped

            # Despill rule: G <= max(R, B) + ~4 on visible pixels
            visible = out[..., 3] > 20
            rb_max = np.maximum(out[..., 0].astype(int), out[..., 2].astype(int))
            self.assertTrue(np.all(out[..., 1].astype(int)[visible] <= rb_max[visible] + 6))

            resized = root / "pet_resized.png"
            matting_utils.key_green(src, resized, size=(60, 80))
            with Image.open(resized) as resized_im:
                self.assertEqual(resized_im.size, (60, 80))

    def test_key_black_arch_and_pet_modes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src_arch = root / "arch.png"
            dst_arch = root / "arch_rgba.png"

            # Bright ring on black bg with a 10x10 interior hole (100px >= 38px),
            # a 4x4 interior dark crevice (16px < 38px), and a 3x3 detached bright speck (9px < 16px).
            arr = np.zeros((120, 120, 3), dtype=np.uint8)
            arr[20:100, 20:100] = [225, 195, 120]
            arr[35:45, 35:45] = [0, 0, 0]       # large interior cutout -> transparent
            arr[70:74, 70:74] = [0, 0, 0]       # small dark crevice -> kept opaque
            arr[5:8, 5:8] = [240, 240, 240]     # tiny detached speck -> dropped
            Image.fromarray(arr, mode="RGB").save(src_arch)

            matting_utils.key_black(src_arch, dst_arch)
            with Image.open(dst_arch) as out_im:
                out = np.asarray(out_im)
            self.assertEqual(out.shape, (120, 120, 4))
            self.assertEqual(int(out[0, 0, 3]), 0)            # exterior black
            self.assertEqual(int(out[40, 40, 3]), 0)          # large interior hole removed
            self.assertGreaterEqual(int(out[71, 71, 3]), 220) # small crevice preserved
            self.assertEqual(int(out[6, 6, 3]), 0)            # tiny speck dropped
            self.assertGreaterEqual(int(out[28, 28, 3]), 240) # main body solid

            # Soft-fur --pet mode on black background
            src_pet = root / "white_pet.png"
            dst_pet = root / "white_pet_rgba.png"
            pet_arr = np.zeros((100, 100, 3), dtype=np.uint8)
            pet_arr[25:75, 25:75] = [245, 242, 238]
            pet_arr[4:9, 4:9] = [245, 242, 238]
            Image.fromarray(pet_arr, mode="RGB").save(src_pet)

            matting_utils.key_black(src_pet, dst_pet, pet_mode=True, size=(80, 80))
            with Image.open(dst_pet) as pet_im:
                pet_out = np.asarray(pet_im)
            self.assertEqual(pet_out.shape, (80, 80, 4))
            self.assertGreaterEqual(int(pet_out[40, 40, 3]), 250)
            self.assertEqual(int(pet_out[4, 4, 3]), 0)

    def test_depth_dome_and_contact_shadow_normal_and_empty_inputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cutout = root / "cutout.png"
            empty = root / "empty.png"

            rgba = np.zeros((120, 120, 4), dtype=np.uint8)
            yy, xx = np.ogrid[:120, :120]
            mask = (xx - 60) ** 2 + (yy - 60) ** 2 <= 32 ** 2
            rgba[mask] = [230, 200, 170, 255]
            Image.fromarray(rgba, mode="RGBA").save(cutout)
            Image.new("RGBA", (64, 64), (0, 0, 0, 0)).save(empty)

            dome_path = root / "dome.png"
            matting_utils.build_depth_dome(cutout, dome_path)
            with Image.open(dome_path) as dome_im:
                self.assertEqual(dome_im.mode, "L")
                dome = np.asarray(dome_im)
            self.assertEqual(int(dome[0, 0]), 0)
            self.assertEqual(int(dome[60, 29]), 0)      # within outer 4px rim -> locked to 0
            self.assertGreater(int(dome[60, 60]), 150)  # pillowy peak at center

            empty_dome = root / "empty_dome.png"
            matting_utils.build_depth_dome(empty, empty_dome)
            with Image.open(empty_dome) as empty_dome_im:
                self.assertEqual(int(np.asarray(empty_dome_im).max()), 0)

            shadow_path = root / "shadow.png"
            matting_utils.build_contact_shadow(cutout, shadow_path, shift_y=12.0, shift_x=8.0)
            with Image.open(shadow_path) as shadow_im:
                shadow = np.asarray(shadow_im)
            self.assertEqual(shadow.shape, (120, 120, 4))
            self.assertTrue(np.all(shadow[..., :3] == np.array([10, 10, 20], dtype=np.uint8)))
            self.assertLessEqual(int(shadow[..., 3].max()), 200)
            # Peak of shadow shifts downward-right near (72, 68)
            peak_y, peak_x = np.unravel_index(np.argmax(shadow[..., 3]), shadow[..., 3].shape)
            self.assertGreater(peak_y, 65)
            self.assertGreater(peak_x, 62)

    def test_align_check_audit_sheet_webp_pack_and_cli_smoke(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rng = np.random.default_rng(42)
            base = rng.integers(30, 225, size=(128, 128, 3), dtype=np.uint8)
            shifted = np.roll(np.roll(base, shift=6, axis=1), shift=-4, axis=0)

            ref_path = root / "ref.png"
            same_path = root / "same.png"
            drift_path = root / "drift.png"
            Image.fromarray(base, mode="RGB").save(ref_path)
            Image.fromarray(base, mode="RGB").resize((64, 64), Image.LANCZOS).save(same_path)
            Image.fromarray(shifted, mode="RGB").save(drift_path)

            buf_ok = io.StringIO()
            with redirect_stdout(buf_ok):
                matting_utils.align_check(ref_path, same_path)
            self.assertIn("status=OK", buf_ok.getvalue())

            buf_drift = io.StringIO()
            with redirect_stdout(buf_drift):
                matting_utils.align_check(ref_path, drift_path)
            self.assertIn("status=DRIFT", buf_drift.getvalue())

            # audit-sheet over 2 inputs -> width = 2*360 + 3*12 = 756, height = 2*480 + 3*12 = 996
            sheet_out = root / "audit" / "sheet.jpg"
            matting_utils.audit_sheet([ref_path, drift_path], sheet_out)
            with Image.open(sheet_out) as sheet_im:
                self.assertEqual(sheet_im.mode, "RGB")
                self.assertEqual(sheet_im.size, (756, 996))

            # webp-pack converts png/jpg/jpeg and ignores non-image files
            pack_in = root / "pack_in"
            pack_out = root / "pack_out"
            pack_in.mkdir()
            Image.fromarray(base, mode="RGB").save(pack_in / "a.png")
            Image.fromarray(base, mode="RGB").save(pack_in / "b.jpg", format="JPEG")
            Image.fromarray(base, mode="RGB").save(pack_in / "c.jpeg", format="JPEG")
            (pack_in / "readme.txt").write_text("ignore me", encoding="utf-8")

            cli_pack = run_cli(MATTING_SCRIPT, "webp-pack", str(pack_in), str(pack_out), "--quality", "85")
            self.assertEqual(cli_pack.returncode, 0, cli_pack.stderr)
            self.assertIn("Packed ", cli_pack.stdout)
            self.assertEqual(sorted(p.name for p in pack_out.iterdir()), ["a.webp", "b.webp", "c.webp"])

            # CLI smoke for align-check and audit-sheet
            cli_align = run_cli(MATTING_SCRIPT, "align-check", str(ref_path), str(ref_path))
            self.assertEqual(cli_align.returncode, 0, cli_align.stderr)
            self.assertIn("status=OK", cli_align.stdout)

            cli_audit = run_cli(
                MATTING_SCRIPT, "audit-sheet", str(ref_path), "-o", str(root / "cli_sheet.png")
            )
            self.assertEqual(cli_audit.returncode, 0, cli_audit.stderr)
            with Image.open(root / "cli_sheet.png") as cli_sheet_im:
                self.assertEqual(cli_sheet_im.size, (384, 996))


if __name__ == "__main__":
    unittest.main()
