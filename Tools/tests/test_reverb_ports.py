"""Bitwise comparison of stock reverbs and their C rewrites."""

import importlib.util
import shutil
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'effects'))
import build_effects as build


def have_llvm():
    try:
        return all(shutil.which(build.tool(tool)) for tool in ('clang', 'ld.lld', 'llvm-objcopy', 'llvm-objdump'))
    except build.BuildError:
        return False


@unittest.skipUnless(importlib.util.find_spec('unicorn') and have_llvm(), 'LLVM and Unicorn are required')
class ReverbPortTests(unittest.TestCase):
    def test_reverb_output_with_feedback_and_trails(self):
        for model, slot in (('cloud_reverb', 10), ('sweetspace_reverb', 8)):
            with self.subTest(model=model):
                self.compare_reverb(model, slot)

    def compare_reverb(self, model, slot):
        import emulate as em

        region = build.memory_map()['REVB']
        meta = build.load_custom(model)
        stock = (build.STOCK / meta['rewrite_of']).read_bytes()
        default = em.default_knobs()['REVB'][slot]
        signal = em.test_signal(720)
        pack = struct.Struct('<128f').pack
        silence = [0.0] * 128

        with tempfile.TemporaryDirectory() as work:
            custom = build.compile_custom(meta, 'REVB', region, Path(work))
        effects = [em.EffectEmulator(data, 'REVB') for data in (stock, custom)]
        for effect in effects:
            effect.init(default)

        def controls(mix, pre_delay, decay, low, high, modulation, trail):
            if slot == 8:
                return [mix, pre_delay, decay, low, high, trail]
            return [mix, pre_delay, decay, low, high, modulation, trail]

        phases = {
            0: (default, True),
            120: (controls(255, 0, 85, 100, 10, 30, 1), True),
            295: (controls(255, 0, 85, 100, 10, 30, 1), False),
            415: (controls(80, 255, 255, 0, 255, 0, 0), True),
            525: (controls(80, 255, 255, 0, 255, 0, 0), False),
            572: (controls(100, 15, 60, 35, 70, 255, 1), True),
        }
        for i, block in enumerate(signal):
            if i in phases:
                knobs, on = phases[i]
                for effect in effects:
                    effect.set_knobs(knobs)
            if 240 <= i < 290 or 605 <= i < 680:
                block = silence
            left, right = (effect.process(block, on=on) for effect in effects)
            self.assertEqual(pack(*left), pack(*right), f'block {i}')

        for effect in effects:
            effect.init(controls(70, 100, 50, 15, 100, 0, 1))
        for i, block in enumerate(signal[:200]):
            left, right = (effect.process(block) for effect in effects)
            self.assertEqual(pack(*left), pack(*right), f'reinitialized block {i}')
