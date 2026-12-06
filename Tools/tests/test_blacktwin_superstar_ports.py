"""Compare the BlackTwin and SuperStar amplifier ports with their stock slots."""

import math
from pathlib import Path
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
class BlackTwinSuperStarPortTests(unittest.TestCase):
    def test_stock_output_with_live_controls_and_reinitialization(self):
        models = ((2, "BlackTwin"), (6, "SuperStarClean"), (13, "SuperStarDrive"))
        region = be.memory_map()["AMP"]
        signal = em.test_signal(25)
        signal[4] = [0.95, -0.8] + [0.0] * (em.BLOCK_FLOATS - 2)
        signal[10] = [0.0] * em.BLOCK_FLOATS
        signal[14] = signal[14][:18]
        signal[15] = []
        signal[21] = signal[21][:2]

        with tempfile.TemporaryDirectory() as temp:
            for slot, name in models:
                with self.subTest(model=name):
                    meta = be.load_custom(f"{name.lower()}_amp")
                    stock_file = f"AMP/{slot:02}_{name}.bin"
                    defaults = em.default_knobs()["AMP"][slot]
                    self.assertEqual(meta["rewrite_of"], stock_file)
                    self.assertEqual([param["default"] for param in meta["params"]], defaults)
                    binary = be.compile_custom(meta, "AMP", region, Path(temp))
                    self.assertLessEqual(len(binary), be.LEGACY_SLOTS["AMP"][2])
                    self.assertEqual(be.blob_name(binary, be.LEGACY_SLOTS["AMP"][1]), name)

                    stock = em.EffectEmulator((be.STOCK / stock_file).read_bytes(), "AMP")
                    port = em.EffectEmulator(binary, "AMP")
                    maxima = [255 if param["max"] == 100 else param["max"] for param in meta["params"]]
                    mixed = [min(value, maximum) for value, maximum in zip([190, 35, 132, 63, 12, 171], maxima)]
                    nearby = [value - 1 for value in mixed]
                    cases = (defaults, [0] * len(defaults), maxima, mixed, nearby)
                    self.check_controls(stock, port, signal, cases)

    def check_controls(self, stock, port, signal, cases):
        for start, initial in enumerate(cases):
            stock.init(initial)
            port.init(initial)
            for index, block in enumerate(signal):
                knobs = cases[(start + index // 5) % len(cases)]
                stock.set_knobs(knobs)
                port.set_knobs(knobs)
                with self.subTest(initial=initial, knobs=knobs, block=index):
                    self.assert_matching_block(stock, port, block, on=index % 9 not in (6, 7))

            for effect in (stock, port):
                effect.set_knobs(cases[0])
                effect._call(effect.init_fn, (em.KNOB_ADDR, em.TAP_ADDR))
            for index, block in enumerate(signal[:4]):
                with self.subTest(initial=initial, reset_block=index):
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
