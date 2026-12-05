"""Bitwise checks for the scalar and envelope stock transcriptions."""

import struct
import tempfile
import unittest
from pathlib import Path

from test_modulation_ports import be, em, have_llvm

MODELS = {
    'comprosso': ('FX1', 'FX2_DRV'),
    'squeezer': ('FX1', 'FX2_DRV'),
    'enhancer': ('FX1', 'FX2_DRV'),
    'acsim': ('FX1', 'FX2_DRV', 'FX3_MOD'),
    'liquidc': ('FX1', 'FX2_DRV', 'FX3_MOD'),
    'voxybass': ('AMP',),
    'alchemypre': ('AMP',),
    'guitareq1': ('EQ',),
    'guitareq2': ('EQ',),
    'basseq1': ('EQ',),
    'basseq2': ('EQ',),
    'bigpie': ('FX1', 'FX2_DRV'),
    'smoothdist': ('FX1', 'FX2_DRV'),
    'crunchist': ('FX1', 'FX2_DRV'),
    'solidsteel': ('FX1', 'FX2_DRV'),
    'drblues': ('FX1', 'FX2_DRV'),
    'smartgate': ('FX1', 'FX2_DRV', 'NR'),
    'fastgate': ('FX1', 'FX2_DRV', 'NR'),
    'sweller': ('FX1', 'FX2_DRV', 'FX3_MOD'),
}


@unittest.skipUnless(em is not None and have_llvm(), 'LLVM and Unicorn are needed')
class ScalarPortTests(unittest.TestCase):
    def test_effects_match_stock_during_control_changes(self):
        defaults = em.default_knobs()
        regions = be.memory_map()
        signal = em.test_signal(112)
        pack = struct.Struct('<128f').pack
        with tempfile.TemporaryDirectory() as tmp:
            for name, groups in MODELS.items():
                for group in groups:
                    with self.subTest(name=name, group=group):
                        meta = be.load_custom(f'{name}_{group.lower()}')
                        slot = int(meta['rewrite_of'].split('/')[1].split('_')[0])
                        stock = (be.STOCK / meta['rewrite_of']).read_bytes()
                        custom = be.compile_custom(meta, group, regions[group], Path(tmp))
                        pair = [em.EffectEmulator(blob, group) for blob in (stock, custom)]
                        initial = defaults[group][slot]
                        if name == 'sweller':
                            initial = [1000, 0]
                            maxima = [4000, 2]
                            minima = [80, 0]
                        else:
                            maxima = [255 if p['max'] == 100 else p['max'] for p in meta['params']]
                            minima = [0] * len(maxima)
                        mixed = [value if i % 2 else maxima[i] for i, value in enumerate(initial)]
                        for fx in pair:
                            fx.init(initial)
                        for i, block in enumerate(signal):
                            if i % 28 == 0:
                                knobs = (initial, minima, maxima, mixed)[i // 28]
                                for fx in pair:
                                    fx.set_knobs(knobs)
                            if i in (33, 69, 81):
                                block = [0.0] * len(block)
                            a, b = (fx.process(block, on=i % 13 != 0) for fx in pair)
                            self.assertEqual(pack(*a), pack(*b), f'block {i}')
                        for fx in pair:
                            fx.init(initial)
                        for block in signal[:3]:
                            a, b = (fx.process(block) for fx in pair)
                            self.assertEqual(pack(*a), pack(*b))
