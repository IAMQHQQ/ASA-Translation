"""Build the simplified Chinese text patch using Python 3.11+ (standard library only)."""
import hashlib
import json
import re
import struct
import zlib
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TARGET = 'ShooterGame/Content/Localization/ShooterGame/zh/ShooterGame.locres'
MAGIC = bytes.fromhex('0e147475674a03fc4a15909dc3377f1b')


def read_jsonc(path):
    # Preserve comment markers and escaped quotes inside source and translation strings.
    tokens = r'"(?:[^"\\]|\\.)*"|//[^\n]*|/\*[\s\S]*?\*/'
    content = path.read_text(encoding='utf-8-sig')
    clean = re.sub(tokens, lambda m: m[0] if m[0].startswith('"') else ' ', content)
    clean = re.sub(r'"(?:[^"\\]|\\.)*"|,(?=\s*[}\]])',
                   lambda m: m[0] if m[0] != ',' else '', clean)
    return json.loads(clean)


def source_crc(source):
    # FCrc::StrCrc32 feeds four bytes per TCHAR (including each surrogate).
    raw = source.encode('utf-16-le')
    data = bytearray(len(raw) * 2)
    data[0::4], data[1::4] = raw[0::2], raw[1::2]
    return zlib.crc32(data)


def expand(text):
    return text.replace('<#RN#>', '\r\n').replace('<#N#>', '\n').replace('<#T#>', '\t')


def bilingual(text, source, config):
    original = source.strip()
    if not original or original in text:
        return text
    if config.get('Item'):
        return f'{text}[{original}]'
    if config.get('Dino'):
        return f'{text}({original})'
    return text


def translations():
    groups = defaultdict(dict)
    for path in sorted(ROOT.rglob('*.jsonc')):
        for name, rows in read_jsonc(path).items():
            for row in rows:
                if 'NamespaceHash' not in row:
                    if 'Trans' in row or 'Source' in row:
                        raise ValueError(f'{path}:{name} missing NamespaceHash')
                    continue  # Traditional Chinese substitution tables
                text = row['Trans']['SC']
                if not text:
                    continue
                namespace, _, key = row['NamespaceHash'].rpartition('::')
                if not key or not isinstance(text, str):
                    raise ValueError(f'{path}:{name} invalid translation')
                explicit = row.get('Config', {}).get('Default_Hash')
                source = expand(row['Source'])
                # ARK's numeric text IDs carry the source CRC unless the table
                # supplies a different one. Named/GUID entries use the original text.
                if explicit not in ('', None):
                    crc = int(explicit)
                elif key.isdecimal() and int(key) <= 0xffffffff:
                    crc = int(key)
                else:
                    crc = source_crc(source)
                groups[namespace][key] = (crc, bilingual(expand(text), source, row.get('Config', {})))
    return groups


def i32(value):
    return struct.pack('<i', value)


def fstring(value):
    if not value:
        return i32(0)
    if value.isascii():
        return i32(len(value) + 1) + value.encode() + b'\0'
    buf = value.encode('utf-16-le') + b'\0\0'
    return i32(-len(buf) // 2) + buf


def locres(groups):
    # Compact (v1) uses a string pool. UE reconstructs FTextKey hashes on load.
    entries = bytearray(i32(len(groups)))
    pool = {}
    for namespace, rows in sorted(groups.items()):
        entries += fstring(namespace) + i32(len(rows))
        for key, (crc, text) in sorted(rows.items()):
            index = pool.setdefault(text, len(pool))
            entries += fstring(key) + struct.pack('<Ii', crc, index)
    header = MAGIC + struct.pack('<Bq', 1, 25 + len(entries))
    return header + entries + i32(len(pool)) + b''.join(map(fstring, pool))


def pak(payload):
    # One uncompressed FPakEntry, repeated in the legacy index. Pak v8B has
    # five empty compression method slots and no path hash or encryption.
    size = len(payload)
    entry = struct.pack('<qqqI20sBI', 0, size, size, 0, hashlib.sha1(payload).digest(), 0, 0)
    index = fstring('../../../') + i32(1) + fstring(TARGET) + entry
    footer = struct.pack('<17xIIqq20s160x', 0x5A6F12E1, 8, len(entry) + size,
                         len(index), hashlib.sha1(index).digest())
    return entry + payload + index + footer


if __name__ == '__main__':
    data = translations()
    count = sum(map(len, data.values()))
    if count < 10000 or not data.get('Content') or not data.get('GraphLiteral'):
        raise ValueError('Incomplete translation tree')
    result = pak(locres(data))
    output = ROOT / 'ASA-zh.pak'
    output.write_bytes(result)
    print(f'{count} translations, {len(data)} namespaces, {len(result)} bytes')
    print(hashlib.sha256(result).hexdigest(), output.name)
