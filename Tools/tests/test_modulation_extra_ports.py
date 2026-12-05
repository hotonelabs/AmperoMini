"""Compare the stock modulation and pitch callbacks with the C ports."""

from pathlib import Path
import struct
import tempfile
import unittest

from test_marshell50jump import HAVE_TOOLS, be, em


@unittest.skipUnless(HAVE_TOOLS and em is not None, 'LLVM and Unicorn are needed')
class ExtraModulationPortTests(unittest.TestCase):
    def test_audio_matches_in_every_stock_slot(self):
        models = {
            'shiver_t': ('ShiverT', ('FX3_MOD',)),
            'acoustic_refiner': ('AcousticRefiner', ('FX3_MOD',)),
            'aozora_chorus': ('AozoraChorus', ('FX1', 'FX2_DRV', 'FX3_MOD')),
            'grand_choruium': ('GrandChoruium', ('FX1', 'FX2_DRV', 'FX3_MOD')),
            'grand_vibrato': ('GrandVibrato', ('FX1', 'FX2_DRV', 'FX3_MOD')),
            'trem_jet': ('TremJet', ('FX3_MOD',)),
            'choruium_b': ('ChoruiumB', ('FX1', 'FX2_DRV', 'FX3_MOD')),
            'clean_octa': ('CleanOcta', ('FX1', 'FX2_DRV', 'FX3_MOD')),
        }
        defaults = em.default_knobs()
        regions = be.memory_map()
        with tempfile.TemporaryDirectory() as directory:
            for family, (name, groups) in models.items():
                for group in groups:
                    with self.subTest(family=family, group=group):
                        meta = be.load_custom(f'{name.lower()}_{group.lower()}')
                        path = be.STOCK / meta['rewrite_of']
                        blob = be.compile_custom(meta, group, regions[group], Path(directory))
                        expected = em.EffectEmulator(path.read_bytes(), group)
                        actual = em.EffectEmulator(blob, group)
                        slot = int(path.name.split('_', 1)[0])
                        self.compare(expected, actual, defaults[group][slot], meta['params'])

    def compare(self, stock, rewrite, defaults, params):
        pair = (stock, rewrite)
        maxima = [param['max'] for param in params]
        free_defaults = [k * 255 // 100 if m == 100 else k for k, m in zip(defaults, maxima)]
        free_maxima = [255 if m == 100 else 0 for m in maxima]
        cases = [free_defaults, [0] * len(maxima), free_maxima, defaults]
        names = [param['name'] for param in params]
        sync_rates = [(i, names.index(name.removesuffix('Sync') + 'Rate'))
                      for i, name in enumerate(names) if name.endswith('Sync')]
        if sync_rates:
            for rate in (0, 4, 10):
                synced = free_defaults.copy()
                for sync_index, rate_index in sync_rates:
                    synced[sync_index], synced[rate_index] = 1, rate
                cases.append(synced)
        if len(sync_rates) > 1:
            for sync_index, rate_index in sync_rates:
                synced = free_defaults.copy()
                synced[sync_index], synced[rate_index] = 1, 4
                cases.append(synced)
        pack = struct.Struct('<128f').pack
        for effect in pair:
            effect.init(cases[0], tap_ms=413)
        for index, block in enumerate(em.test_signal(150)):
            if index % 17 == 0:
                values = cases[(index // 17) % len(cases)]
                for effect in pair:
                    effect.set_knobs(values)
                    effect.m.mem_write(em.TAP_ADDR, struct.pack('<H', 180 + index))
            if index % 23 == 18:
                block = [0.0] * len(block)
            on = index % 19 != 2
            expected = stock.process(block, on=on)
            actual = rewrite.process(block, on=on)
            self.assertEqual(pack(*expected), pack(*actual), f'block {index}')
        for effect in pair:
            effect.set_knobs(defaults)
            effect._call(effect.init_fn, (em.KNOB_ADDR, em.TAP_ADDR))
        for index, block in enumerate(em.test_signal(10)):
            self.assertEqual(pack(*stock.process(block)), pack(*rewrite.process(block)), f'reset block {index}')
