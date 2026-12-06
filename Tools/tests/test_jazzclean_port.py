"""Compare the JazzClean C port with stock AMP slot 04 under Unicorn."""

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
class JazzCleanPortTests(unittest.TestCase):
    def test_stock_output_with_live_controls_and_reinitialization(self):
        meta = be.load_custom("jazzclean_amp")
        stock = (be.STOCK / meta["rewrite_of"]).read_bytes()
        with tempfile.TemporaryDirectory() as temp:
            binary = be.compile_custom(meta, "AMP", be.memory_map()["AMP"], Path(temp))
        self.assertLessEqual(len(binary), be.LEGACY_SLOTS["AMP"][2])
        self.assertEqual(be.blob_name(binary, be.LEGACY_SLOTS["AMP"][1]), "JazzClean")

        stock_amp = em.EffectEmulator(stock, "AMP")
        port_amp = em.EffectEmulator(binary, "AMP")
        defaults = em.default_knobs()["AMP"][4]
        cases = (defaults, [0, 0, 0, 0, 0], [255, 1, 255, 255, 255],
                 [89, 0, 152, 11, 231], [90, 1, 151, 12, 230])
        signal = em.test_signal(32)
        signal[7] = [0.0] * em.BLOCK_FLOATS
        signal[14] = [0.75, -0.375] + [0.0] * (em.BLOCK_FLOATS - 2)
        signal[19] = signal[19][:18]
        signal[20] = []
        signal[30] = signal[30][:2]

        for start, initial in enumerate(cases):
            with self.subTest(initial=initial):
                stock_amp.init(initial)
                port_amp.init(initial)
                for index, block in enumerate(signal):
                    knobs = cases[(start + index // 6) % len(cases)]
                    stock_amp.set_knobs(knobs)
                    port_amp.set_knobs(knobs)
                    self.assert_matching_block(stock_amp, port_amp, block, index % 11 not in (6, 7), index)

                for effect in (stock_amp, port_amp):
                    effect.set_knobs(defaults)
                    effect._call(effect.init_fn, (em.KNOB_ADDR, em.TAP_ADDR))
                for index, block in enumerate(signal[:4]):
                    self.assert_matching_block(stock_amp, port_amp, block, True, index)

    def assert_matching_block(self, stock_amp, port_amp, block, on, index):
        expected = stock_amp.process(block, on=on)
        actual = port_amp.process(block, on=on)
        self.assertTrue(all(math.isfinite(sample) for sample in actual), index)
        format_string = f"<{len(block)}f"
        self.assertEqual(struct.pack(format_string, *actual), struct.pack(format_string, *expected), index)
        if not on:
            self.assertEqual(struct.pack(format_string, *actual), struct.pack(format_string, *block), index)


if __name__ == "__main__":
    unittest.main()
