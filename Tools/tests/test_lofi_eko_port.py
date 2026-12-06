"""Compare LofiEko against its stock DSP slot."""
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
SILENCE = PACK(*([0.0] * 128))


@unittest.skipUnless(HAVE_LLVM and em is not None, 'LLVM and Unicorn are needed')
class LofiEkoPortTests(unittest.TestCase):
    def test_control_changes_bypass_and_wrap(self):
        meta = be.load_custom('lofi_eko')
        stock = (be.STOCK / meta['rewrite_of']).read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            port = be.compile_custom(meta, 'DLY', be.memory_map()['DLY'], Path(tmp))
        pair = [em.EffectEmulator(blob, 'DLY') for blob in (stock, port)]
        for effect in pair:
            effect.init((84, 127, 430, 127, 127, 0, 0))

        def compare(block, on, index):
            expected, actual = (PACK(*effect.process(block, on=on)) for effect in pair)
            self.assertEqual(expected, actual, f'block {index}')
            return expected

        changes = {
            400: (255, 255, 21, 255, 255, 0, 1),
            1050: (205, 99, 10, 15, 35, 1, 1),
            1650: (162, 75, 3980, 64, 0, 0, 0),
            2880: (162, 10, 0, 0, 0, 0, 0),
        }
        signal = em.test_signal(192)
        heard_wet = False
        # Run through the complete 176400-frame delay line before the first clear.
        for index in range(3070):
            if index in changes:
                for effect in pair:
                    effect.set_knobs(changes[index])
            if index == 1300:
                for effect in pair:
                    effect.m.mem_write(em.TAP_ADDR, struct.pack('<H', 333))

            block = signal[index % len(signal)]
            if index == 550:
                block = block.copy()
                block[7], block[28] = 2.0, -1.5
            trailing = 720 <= index < 776
            bypassed = 2900 <= index < 2940
            output = compare(block, not (trailing or bypassed), index)
            if trailing:
                # Stock writes s29/s30 on this path. The emulator initializes them to zero.
                self.assertEqual(output, SILENCE, f'trail at block {index}')
            elif bypassed:
                self.assertEqual(output, PACK(*block), f'bypass at block {index}')
            else:
                heard_wet |= output != PACK(*block)
        self.assertTrue(heard_wet)

        for effect in pair:
            effect.set_knobs(changes[400])
            effect._call(effect.init_fn, (em.KNOB_ADDR, em.TAP_ADDR))
        for index, block in enumerate(signal[:100]):
            compare(block, True, f'after reinit {index}')
