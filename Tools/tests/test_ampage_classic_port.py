"""Compare the AmpageClassic C port with stock AMP slot 48 under Unicorn."""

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
class AmpageClassicPortTests(unittest.TestCase):
    def test_stock_output_with_live_controls_and_reinitialization(self):
        meta = be.load_custom("ampageclassic_amp")
        defaults = em.default_knobs()["AMP"][48]
        self.assertEqual(meta["rewrite_of"], "AMP/48_AmpageClassic.bin")
        self.assertEqual([param["default"] for param in meta["params"]], defaults)
        with tempfile.TemporaryDirectory() as temp:
            binary = be.compile_custom(meta, "AMP", be.memory_map()["AMP"], Path(temp))
        _, base, capacity = be.LEGACY_SLOTS["AMP"]
        self.assertLessEqual(len(binary), capacity)
        self.assertEqual(be.blob_name(binary, base), "AmpageClassic")

        stock = em.EffectEmulator((be.STOCK / meta["rewrite_of"]).read_bytes(), "AMP")
        port = em.EffectEmulator(binary, "AMP")
        cases = (defaults, [0, 0, 0, 0, 0, 0], [100, 100, 100, 2, 100, 100],
                 [37, 89, 23, 3, 14, 72], [255, 255, 255, 4, 255, 255],
                 [37, 90, 22, 3, 15, 72])
        signal = em.test_signal(18)
        signal[1] = [0.9, -0.65] + [0.0] * (em.BLOCK_FLOATS - 2)
        signal[6] = [0.0] * em.BLOCK_FLOATS
        signal[10] = signal[10][:18]
        signal[11] = []
        signal[13] = signal[13][:2]
        for start, initial in enumerate(cases):
            stock.init(initial)
            port.init(initial)
            for index, block in enumerate(signal):
                knobs = cases[(start + index // 3) % len(cases)]
                stock.set_knobs(knobs)
                port.set_knobs(knobs)
                with self.subTest(initial=initial, knobs=knobs, block=index):
                    self.assert_matching_block(stock, port, block, on=index % 7 not in (4, 5))

            for effect in (stock, port):
                effect.set_knobs(defaults)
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
