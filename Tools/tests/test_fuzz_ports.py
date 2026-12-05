"""Compare the Cortex-M7 fuzz ports with the stock effects."""

from pathlib import Path
import struct
import tempfile
import unittest

from test_marshell50jump import HAVE_TOOLS, be, em


@unittest.skipUnless(HAVE_TOOLS and em is not None, 'LLVM and Unicorn are needed')
class FuzzPortTests(unittest.TestCase):
    def test_audio_matches_stock(self):
        defaults = em.default_knobs()
        regions = be.memory_map()
        pack = struct.Struct('<128f').pack
        with tempfile.TemporaryDirectory() as work:
            for group, slots in (('FX1', (26, 27)), ('FX2_DRV', (5, 6))):
                for name, slot in zip(('FaceFuzz', 'BendFuzz'), slots):
                    with self.subTest(group=group, slot=slot):
                        metadata = be.load_custom(f'{name.lower()}_{group.lower()}')
                        stock = (be.STOCK / metadata['rewrite_of']).read_bytes()
                        custom = be.compile_custom(metadata, group, regions[group], Path(work))
                        reference = em.EffectEmulator(stock, group)
                        replacement = em.EffectEmulator(custom, group)
                        variations = [defaults[group][slot], [0, 100], [100, 0], [100, 100]]
                        for effect in (reference, replacement):
                            effect.init(variations[0])
                        for i, signal in enumerate(em.test_signal(64)):
                            for effect in (reference, replacement):
                                effect.set_knobs(variations[(i // 8) % len(variations)])
                            if i % 11 == 0:
                                signal = [0.0] * len(signal)
                            on = i % 13 != 0
                            self.assertEqual(pack(*reference.process(signal, on=on)),
                                             pack(*replacement.process(signal, on=on)),
                                             f'block {i}')
