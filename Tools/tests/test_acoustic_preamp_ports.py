"""Bitwise stock comparison of the acoustic preamps with live control changes."""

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

HAVE_TOOLS = all(shutil.which(name) or shutil.which(f"{name}-18")
                 for name in ("clang", "ld.lld", "llvm-objcopy", "llvm-objdump"))


@unittest.skipUnless(HAVE_TOOLS and em is not None, "LLVM and Unicorn are needed")
class AcousticPreampPortTests(unittest.TestCase):
    def test_stock_audio(self):
        with tempfile.TemporaryDirectory() as temp:
            for number in (1, 2):
                with self.subTest(model=number):
                    self.compare_model(number, Path(temp))

    def compare_model(self, number, directory):
        meta = be.load_custom(f"acousticpreamp{number}_amp")
        binary = be.compile_custom(meta, "AMP", be.memory_map()["AMP"], directory)
        self.assertLessEqual(len(binary), be.LEGACY_SLOTS["AMP"][2])
        self.assertEqual(be.blob_name(binary, be.LEGACY_SLOTS["AMP"][1]), meta["name"])
        stock = em.EffectEmulator((be.STOCK / meta["rewrite_of"]).read_bytes(), "AMP")
        port = em.EffectEmulator(binary, "AMP")
        defaults = em.default_knobs()["AMP"][51 + number]
        settings = [defaults, [0] * 6, [255] * 6, [93, 33, 181, 241, 6, 203],
                    [94, 34, 180, 240, 7, 202]]
        blocks = em.test_signal(17)
        blocks[0] = [0.75, -0.25] + [0.0] * 126
        blocks[4] = []
        blocks[9] = blocks[9][:10]
        blocks[14] = [0.0] * 128
        for start, initial in enumerate(settings):
            with self.subTest(initial=initial):
                for effect in (stock, port):
                    if start == 0:
                        effect.init(initial)
                    else:
                        effect.set_knobs(initial)
                        effect._call(effect.init_fn, (em.KNOB_ADDR, em.TAP_ADDR))
                for i, block in enumerate(blocks):
                    controls = settings[(start + i // 4) % len(settings)]
                    on = i not in (3, 8, 10)
                    stock.set_knobs(controls)
                    port.set_knobs(controls)
                    fmt = f"<{len(block)}f"
                    actual = struct.pack(fmt, *port.process(block, on=on))
                    expected = struct.pack(fmt, *stock.process(block, on=on))
                    self.assertEqual(actual, expected, (i, controls))
                    if not on:
                        self.assertEqual(actual, struct.pack(fmt, *block))


if __name__ == "__main__":
    unittest.main()
