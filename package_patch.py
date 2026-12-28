"""Build the Windows client bundle and the text-only dedicated server PAK."""
import hashlib
import os
from compression import zstd
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile, ZipInfo

import build
import fonts

ROOT = Path(__file__).resolve().parent
RESOURCES = ROOT / 'resources'
STEM = 'ShooterGame-Windows_ArkFGF_P'
SERVER = 'ShooterGame-WindowsServer_ArkFGF_P.pak'
LANGUAGES = ('zh', 'ja', 'de')
CHECKSUMS = {
    'Fonts.ucas': '3376135ddd2cf2e02bfb53a6f77da5fa01af1b09866ef335cc69c31617cfd83d',
    'Fonts.utoc': 'b3318eef54fc7a996f698a2f02e94d8826aacae84ccf63b177fe3869bc3234d9',
    'Engine.locres': '8648f7e09e031e3c5a739662559bd999cf9870ed775e057f62d831c996754b47',
    'Engine.locmeta': 'fb6233db245b34a7d28bc7e875238c23256eea2944df6447861a17ae7b7e6ccd',
}


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def verify_resources(ucas):
    with ucas.open('wb') as output:
        for part in sorted(RESOURCES.glob('Fonts.ucas.*')):
            with part.open('rb') as source:
                shutil.copyfileobj(source, output)
    for name, expected in CHECKSUMS.items():
        path = ucas if name == 'Fonts.ucas' else RESOURCES / name
        if sha(path) != expected:
            raise ValueError(f'Unexpected resource: {name}')
    toc = (RESOURCES / 'Fonts.utoc').read_bytes()
    size = ucas.stat().st_size
    if toc[:16] != b'-==--==--==--==-' or toc[16] != 8:
        raise ValueError('Unexpected IoStore format')
    header, chunks, blocks, stride = struct.unpack_from('<4I', toc, 20)
    seeds, = struct.unpack_from('<I', toc, 84)
    overflow, = struct.unpack_from('<I', toc, 96)
    first = header + chunks * 22 + 4 * (seeds + overflow)
    for pos in range(first, first + blocks * stride, stride):
        offset = int.from_bytes(toc[pos:pos+5], 'little')
        length = int.from_bytes(toc[pos+5:pos+8], 'little')
        if not length or offset + length > size:
            raise ValueError('IoStore block outside UCAS')
    if b'Roboto18_Offline-zhSC.uasset' not in toc or b'Dossier_Troodon.uasset' not in toc:
        raise ValueError('Missing offline resources')
    print(f'IoStore: {chunks} chunks, {blocks} blocks')


def translations():
    groups = build.translations()
    count = sum(map(len, groups.values()))
    if count < 10000 or not groups.get('Content') or not groups.get('GraphLiteral'):
        raise ValueError('Incomplete translation tree')
    print(f'{count} translations, {len(groups)} namespaces')
    return build.locres(groups)


def prepare_client(source, payload):
    fonts.prepare(source)
    engine = source / 'Engine/Content/Localization/Engine'
    engine.mkdir(parents=True)
    shutil.copyfile(RESOURCES / 'Engine.locmeta', engine / 'Engine.locmeta')
    for lang in LANGUAGES:
        target = source / build.TARGET.replace('/zh/', f'/{lang}/')
        target.parent.mkdir(parents=True)
        target.write_bytes(payload)
        (engine / lang).mkdir()
        shutil.copyfile(RESOURCES / 'Engine.locres', engine / lang / 'Engine.locres')


def manifest(folder):
    return {p.relative_to(folder): sha(p) for p in folder.rglob('*') if p.is_file()}


def pack(repak, source, pak):
    extracted = source.with_name(pak.stem + '-extracted')
    subprocess.run([repak, 'pack', '--version', 'V11', '--path-hash-seed', '0',
                    '--compression', 'Zlib', source, pak], check=True,
                   env={**os.environ, 'RAYON_NUM_THREADS': '1'})
    subprocess.run([repak, 'unpack', pak, '-o', extracted], check=True)
    if manifest(source) != manifest(extracted):
        raise ValueError(f'PAK round trip failed: {pak.name}')


def compress_part(source, output, name):
    # Bind the expanded hash and size to the Release asset name.
    dest = output / f'ASA-{name}-{source.stat().st_size}-{sha(source)}{source.suffix}.zst'
    param = zstd.CompressionParameter
    options = {param.compression_level: 6, param.window_log: 27,
               param.enable_long_distance_matching: 1, param.ldm_min_match: 64,
               param.ldm_hash_log: 21}
    data = source.read_bytes()
    dest.write_bytes(zstd.compress(data, options=options))
    if zstd.decompress(dest.read_bytes()) != data:
        raise ValueError(f'Zstd round trip failed: {name}')
    print(sha(dest), dest.name, dest.stat().st_size)


def split_client(repak, source, output):
    original = manifest(source)
    words = source.parent / 'words'
    for lang in LANGUAGES:
        path = build.TARGET.replace('/zh/', f'/{lang}/')
        dest = words / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        (source / path).rename(dest)
    if manifest(words) | manifest(source) != original:
        raise ValueError('Incomplete client resources')
    for name, folder in [('text', words), ('fonts', source)]:
        pak = source.parent / (name + '.pak')
        pack(repak, folder, pak)
        check = source.parent / (name + '-check.pak')
        pack(repak, folder, check)
        if sha(pak) != sha(check):
            raise ValueError(f'Unstable PAK: {name}')
        compress_part(pak, output, name)
    for ext in ('ucas', 'utoc'):
        compress_part(output / (STEM + '.' + ext), output, ext)


def package(repak, output):
    output.mkdir(parents=True, exist_ok=False)
    verify_resources(output / (STEM + '.ucas'))
    shutil.copyfile(RESOURCES / 'Fonts.utoc', output / (STEM + '.utoc'))
    with tempfile.TemporaryDirectory() as tmp:
        payload = translations()
        server = Path(tmp) / 'server'
        target = server / build.TARGET
        target.parent.mkdir(parents=True)
        target.write_bytes(payload)
        pack(repak, server, output / SERVER)

        source = Path(tmp) / 'client'
        prepare_client(source, payload)
        if len(list(source.rglob('*.ufont'))) != 7:
            raise ValueError('Missing client fonts')
        pack(repak, source, output / (STEM + '.pak'))
        shutil.copyfile(source / 'OFL-NotoSansSC.txt', output / 'OFL-NotoSansSC.txt')
        split_client(repak, source, output)
    files = sorted(p for p in output.iterdir() if p.name != SERVER and p.suffix != '.zst')
    archive = output / 'ASA-zh.zip'
    with ZipFile(archive, 'w') as z:
        for path in files:
            z.writestr(ZipInfo(path.name), path.read_bytes())
    with ZipFile(archive) as z:
        if z.testzip() or sorted(z.namelist()) != [p.name for p in files]:
            raise ValueError('Invalid release ZIP')
    for path in files + [archive, output / SERVER]:
        print(sha(path), path.name, path.stat().st_size)


if __name__ == '__main__':
    package(sys.argv[1], Path(sys.argv[2]))
