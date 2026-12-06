"""Compare each additional Cortex-M7 amp port with its stock slot under Unicorn."""

import math
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "effects"))
import build_effects as be
from regenerate_amplifiers import MODELS
from regenerate_baseman import MODELS as BASEMAN_MODELS
from regenerate_glacian import MODELS as GLACIAN_MODELS

VOXY30HW_MODELS = ("03_Voxy30HWNorm", "11_Voxy30HWTB")

try:
    import emulate as em
except ImportError:
    em = None

HAVE_TOOLS = all(shutil.which(tool) or shutil.which(f"{tool}-18")
                 for tool in ("clang", "ld.lld", "llvm-objcopy", "llvm-objdump"))


@unittest.skipUnless(HAVE_TOOLS and em is not None, "LLVM and Unicorn are needed")
class AmplifierPortTests(unittest.TestCase):
    def test_outputs_and_live_controls_match_each_stock_amp(self):
        with tempfile.TemporaryDirectory() as temp:
            for stem in (*MODELS, *BASEMAN_MODELS, *VOXY30HW_MODELS, *GLACIAN_MODELS):
                slot, name = stem.split("_", 1)
                with self.subTest(slot=slot, name=name):
                    meta = be.load_custom(f"{name.lower()}_amp")
                    stock = (be.STOCK / "AMP" / f"{stem}.bin").read_bytes()
                    binary = be.compile_custom(meta, "AMP", be.memory_map()["AMP"], Path(temp))
                    self.assertLessEqual(len(binary), 32 * 1024)
                    self.assertEqual(be.blob_name(binary, be.LEGACY_SLOTS["AMP"][1]), name)
                    stock_amp = em.EffectEmulator(stock, "AMP")
                    port_amp = em.EffectEmulator(binary, "AMP")
                    defaults = em.default_knobs()["AMP"][int(slot)]
                    maxima = [255 if param["max"] == 100 else param["max"] for param in meta["params"]]
                    mixed = [min(value, maximum) for value, maximum in zip((13, 89, 23, 67, 41, 11), maxima)]
                    cases = (defaults, [0] * len(maxima), maxima, mixed)
                    for knobs in cases:
                        with self.subTest(knobs=knobs):
                            stock_amp.init(knobs)
                            port_amp.init(knobs)
                            for index, block in enumerate(em.test_signal(24)):
                                controls = cases[(index // 6) % len(cases)]
                                stock_amp.set_knobs(controls)
                                port_amp.set_knobs(controls)
                                on = index % 7 != 1
                                if index == 17:
                                    block = [0.0] * len(block)
                                expected = stock_amp.process(block, on=on)
                                actual = port_amp.process(block, on=on)
                                self.assertTrue(all(math.isfinite(sample) for sample in actual), index)
                                self.assertEqual(struct.pack("<128f", *expected),
                                                 struct.pack("<128f", *actual), index)
                            for effect in (stock_amp, port_amp):
                                effect.set_knobs(defaults)
                                effect._call(effect.init_fn, (em.KNOB_ADDR, em.TAP_ADDR))
                            for block in em.test_signal(4):
                                self.assertEqual(struct.pack("<128f", *stock_amp.process(block)),
                                                 struct.pack("<128f", *port_amp.process(block)))


if __name__ == "__main__":
    unittest.main()
