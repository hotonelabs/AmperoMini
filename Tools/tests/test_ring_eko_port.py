"""Compare RingEko against its stock DSP slot."""
import shutil
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'effects'))
import build_effects as be

try:
    import emulate as em
except ImportError:
    em = None

HAVE_LLVM = all(shutil.which(tool) or shutil.which(f'{tool}-18')
                for tool in ('clang', 'ld.lld', 'llvm-objcopy', 'llvm-objdump'))
PACK = struct.Struct('<128f').pack


def dsp_controls(mix, feedback, time, ring_mix, frequency, tone, sync, trail):
    # The MCU converts 0..100 controls to 0..255 before sending them to the DSP.
    def scale(value):
        return value * 255 // 100

    return (scale(mix), scale(feedback), time, scale(ring_mix), scale(frequency),
            scale(tone), sync, trail)


@unittest.skipUnless(HAVE_LLVM and em is not None, 'LLVM and Unicorn are needed')
class RingEkoPortTests(unittest.TestCase):
    def test_controls_tail_and_wrap(self):
        meta = be.load_custom('ring_eko')
        stock = (be.STOCK / meta['rewrite_of']).read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            port = be.compile_custom(meta, 'DLY', be.memory_map()['DLY'], Path(tmp))
        pair = [em.EffectEmulator(blob, 'DLY') for blob in (stock, port)]
        for effect in pair:
            effect.init(dsp_controls(50, 50, 430, 50, 50, 50, 0, 0))

        def compare(block, on, index):
            expected, actual = (PACK(*effect.process(block, on=on)) for effect in pair)
            self.assertEqual(expected, actual, f'block {index}')
            return expected != PACK(*block)

        changes = {
            210: dsp_controls(100, 100, 21, 100, 100, 100, 0, 1),
            1300: dsp_controls(95, 25, 10, 15, 8, 45, 1, 1),
            1900: dsp_controls(25, 0, 3980, 0, 0, 0, 0, 0),
        }
        signal = em.test_signal(192)
        heard_tail = False
        # Run through 176400 frames before clearing the delay, with enough
        # high-frequency carrier cycles to enter the large-angle reduction.
        for index in range(3150):
            if index in changes:
                for effect in pair:
                    effect.set_knobs(changes[index])
            if index == 1400:
                for effect in pair:
                    effect.m.mem_write(em.TAP_ADDR, struct.pack('<H', 333))

            block = signal[index % len(signal)]
            if index == 470:
                block = block.copy()
                block[4], block[9] = 4.0, -4.0
            trailing = 680 <= index < 734
            bypassed = 2900 <= index < 2980
            processed = compare(block, not (trailing or bypassed), index)
            heard_tail |= trailing and processed
            if bypassed:
                self.assertFalse(processed, f'bypass at block {index}')
        self.assertTrue(heard_tail)

        for effect in pair:
            effect.set_knobs(changes[210])
            effect._call(effect.init_fn, (em.KNOB_ADDR, em.TAP_ADDR))
        for index, block in enumerate(signal[:80]):
            compare(block, True, f'after reinit {index}')
