"""Compare stereo delay ports against their stock DSP slots."""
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

EFFECTS = {
    'sweetie': (
        (40, 50, 430, 0, 0), (100, 100, 21, 0, 1),
        (90, 40, 10, 1, 1), (25, 0, 3980, 0, 0),
    ),
    'pure_eko': (
        (20, 40, 430, 0, 0), (100, 100, 21, 0, 1),
        (90, 40, 10, 1, 1), (25, 0, 3980, 0, 0),
    ),
    'analog_eko': (
        (30, 40, 430, 0, 0), (100, 100, 21, 0, 1),
        (90, 40, 10, 1, 1), (25, 0, 3980, 0, 0),
    ),
    'mag_eko': (
        (30, 40, 430, 0, 0), (100, 100, 21, 0, 1),
        (90, 40, 10, 1, 1), (25, 0, 3980, 0, 0),
    ),
    'tube_eko': (
        (30, 40, 430, 0, 0), (100, 100, 21, 0, 1),
        (90, 40, 10, 1, 1), (25, 0, 3980, 0, 0),
    ),
    'backmask': (
        (50, 50, 430, 0, 0), (100, 100, 21, 0, 1),
        (90, 40, 10, 1, 1), (25, 0, 1980, 0, 0),
    ),
    'ping_pong': (
        (20, 40, 430, 0, 0), (100, 100, 21, 0, 1),
        (90, 40, 10, 1, 1), (25, 0, 3980, 0, 0),
    ),
    'slapback': (
        (50, 50, 130, 0), (100, 100, 21, 1),
        (90, 40, 0, 1), (25, 0, 280, 0),
    ),
    'trem_eko': (
        (50, 50, 430, 60, 45, 0, 0, 0), (100, 100, 21, 100, 100, 0, 0, 1),
        (90, 40, 10, 75, 5, 1, 1, 1), (25, 0, 3980, 0, 0, 0, 0, 0),
    ),
    'sweep_eko': (
        (50, 50, 280, 50, 50, 0, 0, 0), (100, 100, 21, 100, 100, 0, 0, 1),
        (90, 40, 10, 75, 5, 1, 1, 1), (25, 0, 3980, 0, 0, 0, 0, 0),
    ),
}


@unittest.skipUnless(HAVE_LLVM and em is not None, 'LLVM and Unicorn are needed')
class DelayPortTests(unittest.TestCase):
    def compare_block(self, pair, block, on, index):
        stock, rewritten = (effect.process(block, on=on) for effect in pair)
        self.assertEqual(PACK(*stock), PACK(*rewritten), f'block {index}')
        return PACK(*stock) != PACK(*block)

    def test_mag_eko_impulse_tail(self):
        meta = be.load_custom('mag_eko')
        original = (be.STOCK / meta['rewrite_of']).read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            port = be.compile_custom(meta, 'DLY', be.memory_map()['DLY'], Path(tmp))
        pair = [em.EffectEmulator(blob, 'DLY') for blob in (original, port)]
        for effect in pair:
            effect.init((100, 100, 0, 0, 1))

        heard_tail = False
        for index in range(128):
            block = [0.0] * em.BLOCK_FLOATS
            if index in (0, 15, 31, 91):
                block[28], block[83] = 0.9, -0.75
            if index == 75:
                for effect in pair:
                    effect.set_knobs((100, 100, 0, 0, 0))
            on = index < 48 or index >= 90
            processed = self.compare_block(pair, block, on, index)
            heard_tail |= 48 <= index < 75 and processed
        self.assertTrue(heard_tail)

    def test_delays_match_stock_over_controls_and_wrap(self):
        regions = be.memory_map()
        signal = em.test_signal(192)
        with tempfile.TemporaryDirectory() as tmp:
            for name, controls in EFFECTS.items():
                with self.subTest(effect=name):
                    meta = be.load_custom(name)
                    original = (be.STOCK / meta['rewrite_of']).read_bytes()
                    port = be.compile_custom(meta, 'DLY', regions['DLY'], Path(tmp))
                    pair = [em.EffectEmulator(blob, 'DLY') for blob in (original, port)]
                    for effect in pair:
                        effect.init(controls[0])
                    # More than 176401 frames with the delay active to cover a full
                    # SDRAM wrap. Exercise both tail handling and sync with live controls.
                    wet = False
                    control_changes = dict(zip((600, 1200, 1900), controls[1:]))
                    for index in range(3150):
                        if index in control_changes:
                            for effect in pair:
                                effect.set_knobs(control_changes[index])
                        if index == 1400:
                            for effect in pair:
                                effect.m.mem_write(em.TAP_ADDR, struct.pack('<H', 333))
                        on = not (800 <= index < 860 or 2800 <= index < 2860)
                        block = signal[index % len(signal)]
                        processed = self.compare_block(pair, block, on, index)
                        wet |= on and processed
                    self.assertTrue(wet)

                    for effect in pair:
                        effect.set_knobs(controls[1])
                        effect._call(effect.init_fn, (em.KNOB_ADDR, em.TAP_ADDR))
                    for index, block in enumerate(signal[:80]):
                        self.compare_block(pair, block, True, index)
