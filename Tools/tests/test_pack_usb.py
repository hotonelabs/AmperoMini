"""核对 Ampero Mini 旧版升级程序的 DSP 分包和收尾行为。
Check DSP sector forwarding and finalization with the legacy Ampero Mini updater.
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pack_usb


def simulate_update(size):
    frames = (size + 89) // 90
    announced = size // 4096 + int(frames % 4096 != 0)
    pending = 0
    sent = 0
    for offset in range(0, size, 90):
        pending += min(90, size - offset)
        if pending > 4096:
            pending -= 4096
            sent += 1
        elif offset + 90 >= size:
            pending = 0
            sent += 1
    return pending, sent, announced


class DspUsbSegmentTests(unittest.TestCase):
    def test_november_boot_images(self):
        for size, padding in ((2101220, 0), (2101252, 4064)):
            with self.subTest(size=size):
                image = bytes(size - 4) + bytes.fromhex("ff019d00")
                segment = pack_usb.dsp_usb_segment(image)
                self.assertEqual(segment, image + b"\xff" * padding)
                self.assertEqual(pack_usb.dsp_usb_segment(segment), segment)
                pending, sent, announced = simulate_update(len(segment))
                self.assertEqual((pending, sent), (0, announced))
        self.assertEqual(simulate_update(2101252), (4, 513, 514))

    def test_sector_and_packet_count_boundaries(self):
        for size in (1, 4095, 4096, 4097, 4096 * 90 - 28, 4096 * 90, 4096 * 90 + 1):
            with self.subTest(size=size):
                image = bytes(size)
                segment = pack_usb.dsp_usb_segment(image)
                self.assertEqual(segment, image + b"\xff" * (len(segment) - size))
                pending, sent, announced = simulate_update(len(segment))
                self.assertEqual((pending, sent), (0, announced))

    def test_slot_limit(self):
        image = bytes(pack_usb.DSP_APP_CAPACITY - 1)
        self.assertEqual(pack_usb.dsp_usb_segment(image), image)
        with self.assertRaisesRegex(ValueError, "5 MiB"):
            pack_usb.dsp_usb_segment(image + b"\x00")


if __name__ == "__main__":
    unittest.main()
