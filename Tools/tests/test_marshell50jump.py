"""Experimental C transcription: exact audio and DSP package slot regression checks."""
import json
import math
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'effects'))
import build_effects as be

try:
    import emulate as em
except ImportError:
    em = None
HAVE_TOOLS = all(shutil.which(t) or shutil.which(f'{t}-18')
                 for t in ('clang', 'ld.lld', 'llvm-objcopy', 'llvm-objdump'))


@unittest.skipUnless(HAVE_TOOLS and em is not None, 'LLVM and Unicorn are needed')
class Marshell50JumpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.work.cleanup)
        cls.stock = (be.STOCK / 'AMP/19_Marshell50Jump.bin').read_bytes()
        cls.blob = be.compile_custom(be.load_custom('marshell50jump'), 'AMP',
                                     be.memory_map()['AMP'], Path(cls.work.name))
        cls.defaults = em.default_knobs()['AMP'][19]

    def pair(self, knobs):
        stock = em.EffectEmulator(self.stock, 'AMP')
        rewrite = em.EffectEmulator(self.blob, 'AMP')
        stock.init(knobs)
        rewrite.init(knobs)
        return stock, rewrite

    def assert_audio_equal(self, expected, actual):
        self.assertTrue(all(math.isfinite(x) for x in expected + actual))
        self.assertEqual(struct.pack(f'<{len(expected)}f', *expected),
                         struct.pack(f'<{len(actual)}f', *actual))

    def test_default_and_knob_extremes_are_bit_identical(self):
        cases = [self.defaults, [0] * 6, [100] * 6]
        for i in range(6):
            for value in (0, 100):
                knobs = self.defaults.copy()
                knobs[i] = value
                cases.append(knobs)
        signal = em.test_signal(40)
        for knobs in cases:
            with self.subTest(knobs=knobs):
                stock, rewrite = self.pair(knobs)
                for block in signal:
                    self.assert_audio_equal(stock.process(block), rewrite.process(block))

    def test_live_knobs_bypass_and_reinitialization_are_bit_identical(self):
        stock, rewrite = self.pair(self.defaults)
        cases = [self.defaults, [0] * 6, [100] * 6, [13, 89, 23, 67, 41, 11]]
        for i, block in enumerate(em.test_signal(60)):
            if i % 5 == 0:
                knobs = cases[(i // 5) % len(cases)]
                stock.set_knobs(knobs)
                rewrite.set_knobs(knobs)
            on = i % 7 != 0
            a, b = stock.process(block, on=on), rewrite.process(block, on=on)
            self.assert_audio_equal(a, b)
            if not on:
                self.assert_audio_equal(list(struct.unpack('<128f', struct.pack('<128f', *block))), b)
        stock.init(self.defaults)
        rewrite.init(self.defaults)
        for block in em.test_signal(4):
            self.assert_audio_equal(stock.process(block), rewrite.process(block))

    def test_compiled_blob_can_replace_dsp_slot_19_in_memory(self):
        # Research-only temporary selection. The production selection and MCU
        # tables must stay stock until the performance/integration gates pass.
        selection = Path(self.work.name) / 'selection.json'
        selection.write_text(json.dumps({'AMP': {'replace': {'19': 'custom:marshell50jump'}}}))
        with patch.object(be, 'SELECTION', selection):
            plan = be.plan_slots()
        blobs = {(g, i): (be.STOCK / ref['file']).read_bytes()
                 for g, slots in plan.items() for i, (kind, ref) in enumerate(slots)
                 if kind == 'stock'}
        blobs['AMP', 19] = self.blob
        package = be.build_package(plan, blobs)
        cursor = 4
        for group in be.TARGET_GROUP_ORDER:
            count, = struct.unpack_from('<I', package, cursor)
            cursor += 4
            if group == 'AMP':
                self.assertEqual(count, len(plan['AMP']))
                offset, size = struct.unpack_from('<II', package, cursor + 19 * 8)
                self.assertEqual(package[4 + offset:4 + offset + size], self.blob)
                break
            cursor += count * 8
        else:
            self.fail('AMP group missing')
        self.assertEqual(be.blob_name(self.blob, be.LEGACY_SLOTS['AMP'][1]), 'Marshell50Jump')
        self.assertLessEqual(len(self.blob), 32 * 1024)


if __name__ == '__main__':
    unittest.main()
