"""核对效果选择、自制效果编译和 ADSP_Algor 打包。
Check effect selection, custom effect compilation and ADSP_Algor packing.
"""

import json
import shutil
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "effects"))
import build_effects as be  # noqa: E402

HAVE_LLVM = all(shutil.which(t) or shutil.which(f"{t}-18") for t in ("clang", "ld.lld", "llvm-objcopy"))


def parse_package(data):
    counts, entries, cursor = {}, {}, 4
    for group in be.TARGET_GROUP_ORDER:
        counts[group] = struct.unpack_from("<I", data, cursor)[0]
        cursor += 4
        entries[group] = [struct.unpack_from("<II", data, cursor + 8 * i) for i in range(counts[group])]
        cursor += 8 * counts[group]
    return counts, entries, cursor


class SelectionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.saved = be.SELECTION

    def tearDown(self):
        be.SELECTION = self.saved
        shutil.rmtree(self.tmp)

    def use(self, selection):
        be.SELECTION = self.tmp / "selection.json"
        be.SELECTION.write_text(json.dumps(selection))

    def stock_blobs(self, plan):
        return {(g, i): (be.STOCK / ref["file"]).read_bytes()
                for g, slots in plan.items() for i, (kind, ref) in enumerate(slots) if kind == "stock"}

    def test_stock_selection_rebuilds_the_original_package(self):
        self.use({})
        plan = be.plan_slots()
        package = be.build_package(plan, self.stock_blobs(plan))
        original = be.read_bin2c(be.ALGOR_C)
        if json.loads(self.saved.read_text()).keys() - {"_comment"} and any(
                json.loads(self.saved.read_text()).get(g) for g in be.GROUP_NUM):
            self.skipTest("Effects/selection.json is not stock-only")
        self.assertEqual(package, original)

    def test_clone_slots_and_clone_groups_are_protected(self):
        self.use({"AMP": {"replace": {"57": "custom:example_trem"}}})
        with self.assertRaisesRegex(be.BuildError, "SoundClone"):
            be.plan_slots()
        self.use({"FX1": {"append": ["custom:example_trem"]}})
        with self.assertRaisesRegex(be.BuildError, "can grow"):
            be.plan_slots()
        self.use({"DLY": {"replace": {"17": "custom:example_trem"}}})
        with self.assertRaisesRegex(be.BuildError, "slot must be"):
            be.plan_slots()

    def test_rewrite_is_bound_to_its_original_stock_slot(self):
        ref = "custom:marshell50jump"
        self.use({"AMP": {"replace": {"19": ref}}})
        self.assertEqual(be.plan_slots()["AMP"][19], ("rewrite", "marshell50jump"))
        for selection, message in (
            ({"AMP": {"replace": {"18": ref}}}, "can only replace its stock file"),
            ({"DLY": {"append": [ref]}}, "can only replace its stock file"),
            ({"AMP": {"replace": {"57": ref}}}, "SoundClone"),
        ):
            with self.subTest(selection=selection):
                self.use(selection)
                with self.assertRaisesRegex(be.BuildError, message):
                    be.plan_slots()

    def test_rewrite_can_keep_a_long_stock_name(self):
        self.use({"AMP": {"replace": {"24": "custom:soloist100crunch_amp"}}})
        metas = {}
        plan = be.plan_slots(metas)
        self.assertEqual(plan["AMP"][24], ("rewrite", "soloist100crunch_amp"))
        self.assertEqual(metas["soloist100crunch_amp"]["name"], "Soloist100Crunch")
        self.assertNotIn("Soloist100Crunch", be.mcu_table(plan, metas))

    @unittest.skipUnless(HAVE_LLVM, "clang, ld.lld and llvm-objcopy are needed")
    def test_custom_effect_replaces_and_appends(self):
        self.use({"FX1": {"replace": {"49": "custom:example_trem"}},
                  "FX3_MOD": {"append": ["custom:example_trem"]}})
        plan = be.plan_slots()
        regions = be.memory_map()
        meta = be.load_custom("example_trem")
        blobs = self.stock_blobs(plan)
        for group, slot in (("FX1", 49), ("FX3_MOD", 30)):
            work = self.tmp / group
            work.mkdir()
            blobs[group, slot] = be.compile_custom(meta, group, regions[group], work)
        package = be.build_package(plan, blobs)

        counts, entries, tag = parse_package(package)
        self.assertEqual(counts["FX3_MOD"], 31)
        self.assertEqual(package[tag:tag + 4], be.TAG)
        self.assertEqual(struct.unpack_from("<I", package)[0], sum(package[4:]) & 0xFFFFFFFF)
        for group, slot in (("FX1", 49), ("FX3_MOD", 30)):
            offset, size = entries[group][slot]
            blob = package[4 + offset:4 + offset + size]
            base = be.LEGACY_SLOTS[group][1]
            self.assertEqual(be.blob_name(blob, base), "ExampleTrem")
            _, init, process, magic, _ = struct.unpack_from("<5I", blob)
            self.assertEqual(magic, be.DESCRIPTOR_MAGIC)
            for entry in (init, process):
                self.assertTrue(entry & 1 and base < entry < base + size)

        header = be.slots_header(plan)
        self.assertIn("#define FX3_MOD_ALGOR_AMOUNT  (17+12+1+1)", header)
        table = be.mcu_table(plan, {"example_trem": meta})
        self.assertIn("{FX1_ALGOR_NUM, 49u, \"ExampleTrem\", 5u, CE_FX1_49_P, 0xFFFFu}", table)
        self.assertIn("{FX3_MOD_ALGOR_NUM, 30u, \"ExampleTrem\", 5u, CE_FX3_MOD_30_P, 0x0E1Eu}", table)


if __name__ == "__main__":
    unittest.main()
