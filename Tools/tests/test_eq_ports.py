"""Compare the stock and C EQ cascades in the Cortex-M7 build."""

import json
import math
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from test_marshell50jump import HAVE_TOOLS, be, em


class EqSelectionTests(unittest.TestCase):
    def test_parameter_limits_and_stock_table(self):
        meta = be.load_custom('paraeq_eq')
        self.assertEqual(len(meta['params']), 15)
        with tempfile.TemporaryDirectory() as work:
            selection = Path(work) / 'selection.json'
            with patch.object(be, 'SELECTION', selection):
                baseline = be.mcu_table(be.plan_slots(), {})
                selection.write_text(json.dumps({'EQ': {'replace': {'4': 'custom:paraeq_eq'}}}))
                metas = {}
                plan = be.plan_slots(metas)
                self.assertEqual(plan['EQ'][4], ('rewrite', 'paraeq_eq'))
                self.assertEqual(be.mcu_table(plan, metas), baseline)

            meta['sources'] = ['para_eq.c']
            mock_effect = Path(work) / 'test'
            mock_effect.mkdir()
            metadata = mock_effect / 'effect.json'
            with patch.object(be, 'CUSTOM', Path(work)):
                meta['params'].append({'name': 'Extra', 'max': 100, 'default': 0})
                metadata.write_text(json.dumps(meta))
                with self.assertRaisesRegex(be.BuildError, 'at most 15 params'):
                    be.load_custom('test')
                del meta['rewrite_of']
                metadata.write_text(json.dumps(meta))
                with self.assertRaisesRegex(be.BuildError, 'at most 11 params'):
                    be.load_custom('test')


@unittest.skipUnless(HAVE_TOOLS and em is not None, 'LLVM and Unicorn are needed')
class StockEqPortTests(unittest.TestCase):
    def test_audio_across_gain_changes_bypass_and_reset(self):
        with tempfile.TemporaryDirectory() as work:
            for slot, effect_id, maxima in (
                (4, 'paraeq_eq', [35, 99, 24, 90, 99, 24, 90, 99, 24, 110, 99, 24, 24, 24, 100]),
                (5, 'graphiceq_eq', [24] * 10 + [100]),
                (6, 'veq_eq', [100] * 5),
            ):
                with self.subTest(effect=effect_id):
                    self.compare(slot, effect_id, maxima, Path(work))

    def compare(self, slot, effect_id, maxima, work):
        meta = be.load_custom(effect_id)
        stock_blob = (be.STOCK / meta['rewrite_of']).read_bytes()
        c_blob = be.compile_custom(meta, 'EQ', be.memory_map()['EQ'], work)
        stock, rewrite = [em.EffectEmulator(blob, 'EQ') for blob in (stock_blob, c_blob)]

        defaults = em.default_knobs()['EQ'][slot]
        def dsp_values(values):
            result = [value * 255 // 100 if maximum == 100 else value
                      for value, maximum in zip(values, maxima)]
            if slot == 4:
                result[0] = values[0] * 10 + 50
                result[1] = values[1] + 1
                second = values[3]
                result[3] = (200 + 10 * second if second <= 80 else 100 * second - 7000)
                result[6] = 1000 + values[6] * 100
                result[9] = 5000 + values[9] * 100
            return result

        mapped = dsp_values(defaults)
        extrema = [[0] * len(maxima), maxima]
        mixed = [[maximum * ((band * 7 + start) % 13) // 12
                  for band, maximum in enumerate(maxima)] for start in range(2, 13, 3)]
        cases = [defaults, mapped, *map(dsp_values, extrema + mixed)]
        pack = struct.Struct('<128f').pack
        for knobs in cases:
            for effect in (stock, rewrite):
                effect.init(knobs)
            for block in em.test_signal(16):
                expected, actual = stock.process(block), rewrite.process(block)
                self.assertTrue(all(math.isfinite(sample) for sample in expected + actual))
                self.assertEqual(pack(*expected), pack(*actual), (effect_id, knobs))

        for effect in (stock, rewrite):
            effect.init(mapped)
        for i, block in enumerate(em.test_signal(96)):
            if i % 3 == 0:
                knobs = cases[(i // 3) % len(cases)]
                for effect in (stock, rewrite):
                    effect.set_knobs(knobs)
            if i % 9 == 2:
                block = [0.0] * len(block)
            on = i % 7 != 0
            expected, actual = stock.process(block, on=on), rewrite.process(block, on=on)
            self.assertEqual(pack(*expected), pack(*actual), (effect_id, i))
            if not on:
                self.assertEqual(pack(*block), pack(*actual))

        for effect in (stock, rewrite):
            effect.set_knobs(mapped)
            effect._call(effect.init_fn, (em.KNOB_ADDR, em.TAP_ADDR))
        for block in em.test_signal(16):
            self.assertEqual(pack(*stock.process(block)), pack(*rewrite.process(block)))
