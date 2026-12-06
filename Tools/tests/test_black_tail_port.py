"""Compare BlackTail's Cortex-M7 output bit for bit with both stock slots."""

from pathlib import Path
import struct
import tempfile
import unittest

from test_marshell50jump import HAVE_TOOLS, be, em


@unittest.skipUnless(HAVE_TOOLS and em is not None, 'LLVM and Unicorn are needed')
class BlackTailPortTests(unittest.TestCase):
    def test_audio_matches_stock(self):
        defaults = em.default_knobs()
        regions = be.memory_map()
        signal = em.test_signal(64)
        impulse = [0.75, -0.5] + [0.0] * 126
        silence = [0.0] * 128
        pack = struct.Struct('<128f').pack

        with tempfile.TemporaryDirectory() as work:
            for group, slot in (('FX1', 28), ('FX2_DRV', 7)):
                with self.subTest(group=group):
                    metadata = be.load_custom(f'blacktail_{group.lower()}')
                    stock = (be.STOCK / metadata['rewrite_of']).read_bytes()
                    custom = be.compile_custom(metadata, group, regions[group], Path(work))
                    reference = em.EffectEmulator(stock, group)
                    replacement = em.EffectEmulator(custom, group)
                    initial = defaults[group][slot]
                    settings = (initial, [255, 255, 255], [0, 0, 0],
                                [0, 255, 255], [255, 0, 255], [113, 237, 195])
                    for knobs in settings:
                        with self.subTest(initial=knobs):
                            for effect in (reference, replacement):
                                effect.init(knobs)
                            for block in (impulse, silence, signal[0]):
                                self.assertEqual(pack(*reference.process(block)),
                                                 pack(*replacement.process(block)))

                    for effect in (reference, replacement):
                        effect.init(initial)
                    for i, block in enumerate(signal):
                        knobs = settings[(i // 7) % len(settings)]
                        for effect in (reference, replacement):
                            effect.set_knobs(knobs)
                        if 24 <= i < 28:
                            block = silence
                        elif i >= 46:
                            block = [sample * 5.0 for sample in block]
                        on = i % 9 != 0
                        self.assertEqual(pack(*reference.process(block, on=on)),
                                         pack(*replacement.process(block, on=on)),
                                         f'live block {i}, controls {knobs}, on={on}')
