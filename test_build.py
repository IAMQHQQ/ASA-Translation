import io
import struct
import unittest

import build


def read_string(stream):
    length, = struct.unpack('<i', stream.read(4))
    if length < 0:
        return stream.read(-2 * length).decode('utf-16-le').rstrip('\0')
    return stream.read(length).decode('ascii').rstrip('\0')


class PatchTest(unittest.TestCase):
    def test_roundtrip(self):
        expected = build.translations()
        stream = io.BytesIO(build.locres(expected))
        magic, version, offset, count = struct.unpack('<16sBqi', stream.read(29))
        self.assertEqual(magic.hex(), '0e147475674a03fc4a15909dc3377f1b')
        self.assertEqual(version, 1)
        records = []
        for _ in range(count):
            ns = read_string(stream)
            keys, = struct.unpack('<i', stream.read(4))
            for _ in range(keys):
                key = read_string(stream)
                crc, index = struct.unpack('<Ii', stream.read(8))
                records.append((ns, key, crc, index))
        self.assertEqual(stream.tell(), offset)
        size, = struct.unpack('<i', stream.read(4))
        texts = [read_string(stream) for _ in range(size)]
        self.assertFalse(stream.read())
        for ns, key, crc, index in records:
            self.assertEqual(expected[ns][key], (crc, texts[index]))
        for token in ('<#RN#>', '<#N#>', '<#T#>'):
            self.assertFalse(any(token in text for text in texts))
        self.assertEqual(build.expand('<#RN#><#N#><#T#>'), '\r\n\n\t')
        self.assertIn('石头[Stone]', texts)
        self.assertIn('渡渡鸟(Dodo)', texts)
        self.assertEqual(build.bilingual('确定', 'OK', {}), '确定')
        self.assertEqual(build.source_crc('Drag a skill to your hotbar to equip it.'), 1739159378)
