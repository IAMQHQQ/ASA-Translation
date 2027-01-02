"""Prepare runtime font faces for repak. Use the pinned, unmodified Noto Sans SC OTFs."""
import hashlib
import struct
import subprocess
import sys
from pathlib import Path

REVISION = '165c01b46ea533872e002e0785ff17e44f6d97d8'
SOURCE = 'https://raw.githubusercontent.com/notofonts/noto-cjk/' + REVISION
FONTS = {
    'Regular': 'fc0fda9394367c16c1af7555a2ae4d5e2e6a6f02',
    'Bold': 'bcc11bc30e65b69b9e5a508c3e2138197c5543cf',
}
FACES = {
    'Content/ASA/UI/DiscordUI/Font/NotoSansJP-VariableFont_wght.ufont': 'Regular',
    'Content/Dragontopia/Structures/PotionStation/FontFace_PotionStationBook.ufont': 'Regular',
    'Content/PrimalEarth/UI/Fonts/GOBOLD_BOLD.ufont': 'Bold',
    'Content/PrimalEarth/UI/Fonts/OpenSans-Regular.ufont': 'Regular',
    'Content/PrimalEarth/UI/Fonts/Sansation_Bold.ufont': 'Bold',
    'Plugins/cfcore_ui/Content/Tools/Font/Sansation/Sansation_Bold.ufont': 'Bold',
    'Plugins/cfcore_ui/Content/Tools/Font/Sansation/Sansation_Regular.ufont': 'Regular',
}


def fetch(path, expected):
    content = subprocess.check_output(['curl', '-fsSL', '--retry', '3', SOURCE + '/' + path])
    blob = f'blob {len(content)}\0'.encode() + content
    if hashlib.sha1(blob).hexdigest() != expected:
        raise ValueError('Unexpected upstream file: ' + path)
    return content


def prepare(output):
    output.mkdir(parents=True, exist_ok=False)
    license_text = fetch('LICENSE', 'd952d62c065f3f35fb83a173496e90b21525aef3')
    (output / 'OFL-NotoSansSC.txt').write_bytes(license_text)
    fonts = {style: fetch(f'Sans/SubsetOTF/SC/NotoSansSC-{style}.otf', oid)
             for style, oid in FONTS.items()}
    for name, style in FACES.items():
        data = fonts[style]
        if data[:4] != b'OTTO':
            raise ValueError('Expected OpenType font')
        dest = output / 'ShooterGame' / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(struct.pack('<I', len(data)) + data)


if __name__ == '__main__':
    prepare(Path(sys.argv[1]))
