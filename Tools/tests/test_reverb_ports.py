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
from regenerate_reverb import MODELS


def have_llvm():
    try:
        return all(shutil.which(build.tool(tool)) for tool in ('clang', 'ld.lld', 'llvm-objcopy', 'llvm-objdump'))
    except build.BuildError:
        return False


@unittest.skipUnless(importlib.util.find_spec('unicorn') and have_llvm(), 'LLVM and Unicorn are required')
class ReverbPortTests(unittest.TestCase):
    def test_reverb_output_with_feedback_and_trails(self):
        for model, slot in (('sweetspace_reverb', 8), ('shimmer_reverb', 9), ('cloud_reverb', 10)):
            with self.subTest(model=model):
                self.compare_reverb(model, slot)

    def test_four_delay_reverbs_match_stock(self):
        import emulate as em

        group = 'REVB'
        region = build.memory_map()[group]
        defaults = em.default_knobs()[group]
        signal = em.test_signal(352)
        pack = struct.Struct('<128f').pack
        silence = [0.0] * 128

        with tempfile.TemporaryDirectory() as work:
            for slot in range(8):
                _, model, *_ = MODELS[slot]
                with self.subTest(slot=slot, model=model):
                    meta = build.load_custom(model)
                    stock = (build.STOCK / meta['rewrite_of']).read_bytes()
                    custom = build.compile_custom(meta, group, region, Path(work))
                    effects = [em.EffectEmulator(blob, group) for blob in (stock, custom)]
                    for effect in effects:
                        effect.init(defaults[slot])
                    maximums = [param['max'] for param in meta['params']]
                    trail = maximums[:-1] + [1]
                    sweep = maximums[:-1] + [0]
                    phases = {63: trail, 134: sweep, 245: defaults[slot]}
                    for i, block in enumerate(signal):
                        if i in phases:
                            for effect in effects:
                                effect.set_knobs(phases[i])
                        if 145 <= i < 191 or 268 <= i < 304:
                            block = silence
                        on = not (109 <= i < 134 or 210 <= i < 244)
                        original, rewrite = (effect.process(block, on=on) for effect in effects)
                        self.assertEqual(pack(*original), pack(*rewrite), f'block {i}')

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
            if slot in (8, 9):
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
