"""核对软件双精度替换的编码和打包。
Check the soft-float replacement encodings and their use in the package build.
"""

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "effects"))
import build_effects as be  # noqa: E402
import softfloat_stubs as ss  # noqa: E402

TABLE = be.STOCK / "softfloat_patches.json"

try:
    import unicorn  # noqa: F401
    HAVE_UNICORN = shutil.which("llvm-objdump") is not None
except ImportError:
    HAVE_UNICORN = False


class StubTests(unittest.TestCase):
    def test_branch_encoding(self):
        # b.w backwards and forwards, checked against llvm-objdump
        self.assertEqual(ss.branch_w(0x42638, 0x41D4C).hex(), "fff788bb")
        self.assertEqual(ss.branch_w(0x1000, 0x2000).hex(), "00f0febf")
        with self.assertRaises(ValueError):
            ss.branch_w(0x1000, 0x1001)

    def test_alias_branches_to_dadd(self):
        patches = [(0x41D4C, "dadd"), (0x42634, "dsub@")]
        out = ss.apply_patches(bytes(0x3000), 0x40000, patches)
        self.assertEqual(out[0x1D4C:0x1D4C + len(ss.STUBS["dadd"])], ss.STUBS["dadd"])
        self.assertEqual(out[0x2634:0x263C].hex(), "83f00043fff788bb")

    def test_table_matches_stock_binaries(self):
        table = json.loads(TABLE.read_text(encoding="utf-8"))
        manifest = json.loads((be.STOCK / "manifest.json").read_text(encoding="utf-8"))
        groups = {e["file"]: g for g, entries in manifest.items() for e in entries}
        for file, entry in table.items():
            blob = (be.STOCK / file).read_bytes()
            patched = ss.patch_stock(blob, be.LEGACY_SLOTS[groups[file]][1], entry)
            self.assertEqual(len(patched), len(blob))
            self.assertNotEqual(patched, blob)
            self.assertEqual(patched[:20], blob[:20], "descriptor must stay as it is")


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.saved = be.SELECTION

    def tearDown(self):
        be.SELECTION = self.saved
        shutil.rmtree(self.tmp)

    def test_optimize_flag(self):
        be.SELECTION = self.tmp / "selection.json"
        be.SELECTION.write_text(json.dumps({}))
        self.assertEqual(be.optimize_table(), {})
        be.SELECTION.write_text(json.dumps({"optimize": True}))
        self.assertTrue(be.optimize_table())
        be.plan_slots()  # the key is accepted
        be.SELECTION.write_text(json.dumps({"optimize": "yes"}))
        with self.assertRaises(be.BuildError):
            be.optimize_table()


@unittest.skipUnless(HAVE_UNICORN, "unicorn and llvm-objdump are needed")
class EmulatedTests(unittest.TestCase):
    def test_detune_stays_bit_identical(self):
        import emulate as em
        import softfloat_patch as sp
        manifest = json.loads((be.STOCK / "manifest.json").read_text(encoding="utf-8"))
        entry = manifest["FX3_MOD"][4]
        blob = (be.STOCK / entry["file"]).read_bytes()
        table = json.loads(TABLE.read_text(encoding="utf-8"))
        patched = ss.patch_stock(blob, be.LEGACY_SLOTS["FX3_MOD"][1], table[entry["file"]])
        knobs = em.default_knobs()["FX3_MOD"][4]
        _, identical = sp.compare_audio(blob, patched, "FX3_MOD", knobs, blocks=20)
        self.assertTrue(identical)
        _, before, _, _ = em.measure(blob, "FX3_MOD", knobs, 8)
        _, after, _, _ = em.measure(patched, "FX3_MOD", knobs, 8)
        self.assertLess(after, before * 0.7)


if __name__ == "__main__":
    unittest.main()
