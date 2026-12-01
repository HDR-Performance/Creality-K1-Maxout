"""Strict offline OTA data verifier. Never executes vendor content."""
import re
import stat
from pathlib import Path

MAX_IMAGE_BYTES = 1024 ** 3
MD5 = r'[0-9a-f]{32}'
VERSION = r'[0-9]+(?:\.[0-9]+){1,7}'


def parse_manifest(text):
    """Accept only the observed assignment grammar, not shell syntax."""
    lines = [line for line in text.splitlines() if line]
    if not lines or not re.fullmatch('ota_version=' + VERSION, lines[0]):
        raise ValueError('missing/invalid ota_version')
    images = []
    fields = ('img_type', 'img_name', 'img_size', 'img_md5')
    if not (len(lines) - 1) or (len(lines) - 1) % 4:
        raise ValueError('incomplete image record')
    for start in range(1, len(lines), 4):
        values = []
        for key, line in zip(fields, lines[start:start + 4]):
            if not line.startswith(key + '='):
                raise ValueError('unexpected/duplicate/out-of-order field')
            values.append(line[len(key) + 1:])
        kind, name, size, seed = values
        if kind not in ('kernel', 'rootfs', 'rtos'):
            raise ValueError('unsupported image type')
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}', name) or name.endswith('.'):
            raise ValueError('unsafe image name')
        if name.split('.')[0].upper() in {'CON', 'PRN', 'AUX', 'NUL', *(f'COM{i}' for i in range(10)), *(f'LPT{i}' for i in range(10))}:
            raise ValueError('reserved image name')
        if not re.fullmatch(r'[1-9][0-9]{0,9}', size) or int(size) > MAX_IMAGE_BYTES:
            raise ValueError('invalid image size')
        if not re.fullmatch(MD5, seed):
            raise ValueError('invalid seed MD5')
        if any(i['type'] == kind or i['name'].casefold() == name.casefold() for i in images):
            raise ValueError('duplicate image')
        images.append(dict(type=kind, name=name, size=int(size), seed=seed))
    return dict(version=lines[0].split('=')[1], images=images)


def read_regular(path, limit):
    try:
        path = path.absolute()
        for component in (*reversed(path.parents), path):
            info = component.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
                raise ValueError('link/reparse input: ' + str(component))
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError('nonregular/hardlink input: ' + str(path))
        if info.st_size > limit:
            raise ValueError('oversized input: ' + str(path))
        with path.open('rb') as stream:
            data = stream.read(limit + 1)
        if len(data) > limit:
            raise ValueError('oversized input: ' + str(path))
        return data
    except OSError as error:
        raise ValueError('unreadable/missing input: ' + str(path)) from error


def verify_payloads(package, *, reconstruct=None):
    """Hash local extracted payloads in chain order; never execute input."""
    import hashlib
    for candidate in (package, reconstruct):
        if candidate is not None:
            raw = str(candidate).replace('\\', '/')
            if raw.startswith('//') or re.match(r'^[A-Za-z][A-Za-z0-9+.-]*://', raw):
                raise ValueError('offline verifier requires local paths, not UNC/URLs')
    package = Path(package)
    config = read_regular(package / 'ota_config.in', 65536).decode('ascii')
    if not re.fullmatch('current_version=(' + VERSION + r')(?:\r?\n)?', config):
        raise ValueError('invalid config')
    version = config.rstrip('\r\n').split('=')[1]
    payload = package / ('ota_v' + version)
    if {p.name for p in package.iterdir()} != {'ota_config.in', payload.name}:
        raise ValueError('unexpected package entries')
    manifest = parse_manifest(read_regular(payload / 'ota_update.in', 65536).decode('ascii'))
    if manifest['version'] != version:
        raise ValueError('config/manifest version mismatch')
    marker = 'ota_v' + version + '.ok'
    read_regular(payload / marker, 65536)
    expected_files = {'ota_update.in', marker}
    results = []
    for image in manifest['images']:
        name, previous = image['name'], image['seed']
        listname = f'ota_md5_{name}.{previous}'
        expected_files.add(listname)
        digests = read_regular(payload / listname, 330000).decode('ascii').splitlines()
        if not 1 <= len(digests) <= 10000 or any(not re.fullmatch(MD5, d) for d in digests):
            raise ValueError('invalid chunk MD5 list')
        sha = hashlib.sha256()
        md5 = hashlib.md5()
        total = 0
        chunks = []
        for index, expected in enumerate(digests):
            filename = f'{name}.{index:04d}.{previous}'
            expected_files.add(filename)
            data = read_regular(payload / filename, min(1048576, image['size'] - total))
            if not data or len(data) > min(1048576, image['size'] - total):
                raise ValueError('empty/oversized chunk size: ' + filename)
            sha.update(data)
            md5.update(data)
            total += len(data)
            previous = hashlib.md5(data).hexdigest()
            if previous != expected:
                raise ValueError('chunk MD5 mismatch: ' + filename)
            chunks.append(dict(name=filename, bytes=len(data), md5=previous))
        if total != image['size']:
            raise ValueError('incomplete payload size: ' + name)
        results.append(image | dict(bytes=total, chunk_count=len(chunks), chunks=chunks,
                                    sha256=sha.hexdigest(), md5=md5.hexdigest()))
    if {p.name for p in payload.iterdir()} != expected_files:
        raise ValueError('unexpected payload entries')
    if reconstruct is not None:
        out = Path(reconstruct).absolute()
        # A quiescent local workspace is required; reject ancestor links and
        # use exclusive creation. Never merge with or overwrite an old tree.
        for parent in (*reversed(out.parents),):
            info = parent.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
                raise ValueError('link/reparse output ancestor')
        if out == package.absolute() or package.absolute() in out.parents:
            raise ValueError('output must be outside package')
        out.mkdir()
        try:
            for image in results:
                with (out / image['name']).open('xb') as stream:
                    for chunk in image['chunks']:
                        data = read_regular(payload / chunk['name'], chunk['bytes'])
                        if len(data) != chunk['bytes'] or hashlib.md5(data).hexdigest() != chunk['md5']:
                            raise ValueError('input changed during reconstruction')
                        stream.write(data)
                with (out / image['name']).open('rb') as stream:
                    if hashlib.file_digest(stream, 'sha256').hexdigest() != image['sha256']:
                        raise ValueError('reconstructed SHA-256 mismatch')
        except BaseException:
            import shutil
            shutil.rmtree(out)
            raise
    return dict(version=version, images=results)


def main(argv=None):
    import argparse
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', help='local directory containing ota_config.in')
    parser.add_argument('--reconstruct', help='new output directory outside input; parent must exist')
    args = parser.parse_args(argv)
    try:
        result = verify_payloads(args.package, reconstruct=args.reconstruct)
    except (ValueError, OSError) as error:
        print(json.dumps(dict(status='rejected', error=str(error)), indent=2))
        return 1
    print(json.dumps(dict(status='verified', publisher_authenticity='not assessed', **result), indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

