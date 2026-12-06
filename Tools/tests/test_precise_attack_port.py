"""Compare the PreciseAttack C port with both stock slots under Unicorn."""

from pathlib import Path
import math
import shutil
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "effects"))
import build_effects as be

try:
    import emulate as em
except ImportError:
    em = None


HAVE_TOOLS = all(shutil.which(tool) or shutil.which(f"{tool}-18")
                 for tool in ("clang", "ld.lld", "llvm-objcopy", "llvm-objdump"))


@unittest.skipUnless(HAVE_TOOLS and em is not None, "LLVM and Unicorn are needed")
class PreciseAttackPortTests(unittest.TestCase):
    def test_stock_output_with_live_controls_and_reinitialization(self):
        signal = em.test_signal(18)
        signal[1] = [0.9, -0.65] + [0.0] * (em.BLOCK_FLOATS - 2)
        signal[3] = [0.00004, -0.00011] * em.FRAMES
        signal[6] = [0.0] * em.BLOCK_FLOATS
        signal[10] = signal[10][:18]
        signal[11] = []
        signal[13] = signal[13][:2]

        for group in ("FX1", "FX2_DRV"):
            meta = be.load_custom(f"preciseattack_{group.lower()}")
            defaults = em.default_knobs()[group][54]
            self.assertEqual(meta["rewrite_of"], f"{group}/54_PreciseAttack.bin")
            self.assertEqual([param["default"] for param in meta["params"]], defaults)
            with tempfile.TemporaryDirectory() as temp:
                binary = be.compile_custom(meta, group, be.memory_map()[group], Path(temp))
            _, base, capacity = be.LEGACY_SLOTS[group]
            self.assertLessEqual(len(binary), capacity)
            self.assertEqual(be.blob_name(binary, base), "PreciseAttack")

            stock = em.EffectEmulator((be.STOCK / meta["rewrite_of"]).read_bytes(), group)
            port = em.EffectEmulator(binary, group)
            cases = (defaults, [0, 0, 0, 0, 0], [100, 100, 100, 2, 100],
                     [71, 15, 53, 3, 51], [255, 255, 255, 4, 255], [13, 89, 23, 5, 14])
            for start, initial in enumerate(cases):
                stock.init(initial)
                port.init(initial)
                for index, block in enumerate(signal):
                    knobs = cases[(start + index // 3) % len(cases)]
                    stock.set_knobs(knobs)
                    port.set_knobs(knobs)
                    with self.subTest(group=group, initial=initial, knobs=knobs, block=index):
                        self.assert_matching_block(stock, port, block, on=index % 7 not in (4, 5))

                for effect in (stock, port):
                    effect.set_knobs(defaults)
                    effect._call(effect.init_fn, (em.KNOB_ADDR, em.TAP_ADDR))
                for index, block in enumerate(signal[:4]):
                    with self.subTest(group=group, initial=initial, reset_block=index):
                        self.assert_matching_block(stock, port, block, on=True)

    def assert_matching_block(self, stock, port, block, on):
        expected = stock.process(block, on=on)
        actual = port.process(block, on=on)
        self.assertTrue(all(math.isfinite(sample) for sample in actual))
        sample_format = f"<{len(block)}f"
        self.assertEqual(struct.pack(sample_format, *actual), struct.pack(sample_format, *expected))
        if not on:
            self.assertEqual(struct.pack(sample_format, *actual), struct.pack(sample_format, *block))


if __name__ == "__main__":
    unittest.main()
