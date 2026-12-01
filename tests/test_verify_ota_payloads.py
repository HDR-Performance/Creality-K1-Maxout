"""Offline synthetic fixtures only: no firmware execution or device access."""
import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest

# Hermes Windows launchers can override TEMP; keep fixtures in profile scratch.
_scratch = Path.home() / 'AppData/Local/hermes/profiles/printer-firmware/cache/scratch'
if _scratch.is_dir():
    tempfile.tempdir = str(_scratch)

SPEC = importlib.util.spec_from_file_location('verify_ota_payloads', Path(__file__).parents[1] / 'tools/verify_ota_payloads.py')
ota = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ota)


class PayloadTests(unittest.TestCase):
    def fixture(self, base):
        base = Path(base)
        base.mkdir(exist_ok=True)
        seed = hashlib.md5(b'abcdef').hexdigest()
        (base / 'ota_config.in').write_text('current_version=1.2.3\n')
        payload = base / 'ota_v1.2.3'
        payload.mkdir()
        (payload / 'ota_update.in').write_text('ota_version=1.2.3\n\nimg_type=kernel\nimg_name=xImage\nimg_size=6\nimg_md5=' + seed + '\n')
        (payload / 'ota_v1.2.3.ok').write_text('\n')
        digests = [hashlib.md5(b).hexdigest() for b in (b'abc', b'def')]
        (payload / ('ota_md5_xImage.' + seed)).write_text('\n'.join(digests) + '\n')
        chunks = []
        previous = seed
        for index, data in enumerate((b'abc', b'def')):
            chunk = payload / f'xImage.{index:04d}.{previous}'
            chunk.write_bytes(data)
            chunks.append(chunk)
            previous = digests[index]
        return payload, chunks

    def test_valid_chain_hashes_in_sequence(self):
        self.assertTrue(callable(getattr(ota, 'verify_payloads', None)), 'payload verifier missing')
        with tempfile.TemporaryDirectory() as base:
            self.fixture(base)
            result = ota.verify_payloads(base)
            image = result['images'][0]
            self.assertEqual(image['bytes'], 6)
            self.assertEqual(image['chunk_count'], 2)
            self.assertEqual(image['sha256'], hashlib.sha256(b'abcdef').hexdigest())

    def test_chunk_digests_and_list_syntax_are_enforced(self):
        for mutation in ('corrupt', 'nonhex', 'blank', 'empty'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as base:
                payload, chunks = self.fixture(base)
                md5list = next(payload.glob('ota_md5_*'))
                if mutation == 'corrupt':
                    chunks[-1].write_bytes(b'xyz')
                else:
                    md5list.write_text({'nonhex': 'g'*32+'\n', 'blank': md5list.read_text()+'\n', 'empty': ''}[mutation])
                with self.assertRaises(ValueError):
                    ota.verify_payloads(base)

    def test_exact_size_not_greater_or_equal(self):
        for size in (5, 7):
            with self.subTest(size=size), tempfile.TemporaryDirectory() as base:
                payload, _ = self.fixture(base)
                manifest = payload / 'ota_update.in'
                manifest.write_text(manifest.read_text().replace('img_size=6', f'img_size={size}'))
                with self.assertRaisesRegex(ValueError, 'size'):
                    ota.verify_payloads(base)

    def test_closed_inventory_and_control_metadata(self):
        for mutation in ('extra', 'extra_root', 'version', 'config', 'marker', 'missing', 'wrong_suffix', 'oversize_metadata'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as base:
                payload, chunks = self.fixture(base)
                if mutation == 'extra': (payload / 'unused').write_bytes(b'x')
                if mutation == 'extra_root': (Path(base) / 'unused').write_bytes(b'x')
                if mutation == 'version':
                    m = payload / 'ota_update.in'
                    m.write_text(m.read_text().replace('ota_version=1.2.3', 'ota_version=9.8.7'))
                if mutation == 'config': (Path(base) / 'ota_config.in').write_text('current_version=../../outside\n')
                if mutation == 'marker': (payload / 'ota_v1.2.3.ok').unlink()
                if mutation == 'missing': chunks[-1].unlink()
                if mutation == 'wrong_suffix': chunks[-1].rename(payload / ('xImage.0001.' + '0'*32))
                if mutation == 'oversize_metadata': (Path(base) / 'ota_config.in').write_bytes(b'x' * 65537)
                with self.assertRaises(ValueError):
                    ota.verify_payloads(base)

    def test_symlink_files_directories_and_ancestors_rejected(self):
        for target in ('chunk', 'payload', 'package_ancestor'):
            with self.subTest(target=target), tempfile.TemporaryDirectory() as base:
                root = Path(base) / 'package'
                payload, chunks = self.fixture(root)
                original = {'chunk': chunks[0], 'payload': payload, 'package_ancestor': root}[target]
                saved = Path(base) / 'saved'
                original.rename(saved)
                try:
                    original.symlink_to(saved, target_is_directory=target != 'chunk')
                except OSError as error:
                    # Windows without SeCreateSymbolicLinkPrivilege: real NTFS
                    # junctions exercise reparse rejection; hardlinks file guard.
                    if getattr(error, 'winerror', None) != 1314:
                        raise
                    if target == 'chunk':
                        original.hardlink_to(saved)
                    else:
                        import subprocess
                        subprocess.run(['cmd.exe', '/d', '/c', 'mklink', '/J', str(original), str(saved)], check=True, capture_output=True)
                with self.assertRaisesRegex(ValueError, 'link|reparse'):
                    ota.verify_payloads(root)

    def test_windows_reserved_image_names_rejected(self):
        good = 'ota_version=1.2.3\nimg_type=kernel\nimg_name=CON.bin\nimg_size=6\nimg_md5=' + 'a'*32 + '\n'
        with self.assertRaises(ValueError):
            ota.parse_manifest(good)

    def test_reconstruction_is_validated_before_output_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as base:
            root = Path(base) / 'package'
            _, chunks = self.fixture(root)
            out = Path(base) / 'rebuilt'
            result = ota.verify_payloads(root, reconstruct=out)
            self.assertEqual((out / 'xImage').read_bytes(), b'abcdef')
            self.assertEqual(result['images'][0]['sha256'], hashlib.sha256((out / 'xImage').read_bytes()).hexdigest())
            with self.assertRaises((ValueError, FileExistsError)):
                ota.verify_payloads(root, reconstruct=out)
            self.assertEqual((out / 'xImage').read_bytes(), b'abcdef')
            chunks[-1].write_bytes(b'bad')
            failed_out = Path(base) / 'must-not-exist'
            with self.assertRaises(ValueError):
                ota.verify_payloads(root, reconstruct=failed_out)
            self.assertFalse(failed_out.exists())

    def test_cli_json_success_and_nonzero_failure(self):
        import json
        import subprocess
        import sys
        with tempfile.TemporaryDirectory() as base:
            _, chunks = self.fixture(base)
            command = [sys.executable, str(Path(ota.__file__)), base]
            valid = subprocess.run(command, capture_output=True, text=True, timeout=15)
            self.assertEqual(valid.returncode, 0, valid.stderr)
            self.assertEqual(json.loads(valid.stdout)['status'], 'verified')
            chunks[-1].write_bytes(b'bad')
            invalid = subprocess.run(command, capture_output=True, text=True, timeout=15)
            self.assertEqual(invalid.returncode, 1)
            self.assertEqual(json.loads(invalid.stdout)['status'], 'rejected')

    def test_remote_paths_rejected_before_filesystem_access(self):
        from unittest.mock import patch
        # A tripwire, not mocked validation: guarantees this negative test
        # cannot contact a network share even before the guard exists.
        for remote in ('//offline-test.invalid/share/package', r'\\offline-test.invalid\share\package', 'https://offline-test.invalid/payload'):
            with self.subTest(remote=remote), patch.object(ota, 'read_regular', side_effect=AssertionError('filesystem access attempted')):
                with self.assertRaisesRegex(ValueError, 'local|offline'):
                    ota.verify_payloads(remote)
                with self.assertRaisesRegex(ValueError, 'local|offline'):
                    ota.verify_payloads('.', reconstruct=remote)

    def test_manifest_is_literal_strict_data(self):
        good = 'ota_version=1.2.3\n\nimg_type=kernel\nimg_name=xImage\nimg_size=6\nimg_md5=' + 'a' * 32 + '\n'
        self.assertTrue(callable(getattr(ota, 'parse_manifest', None)), 'manifest parser missing')
        parsed = ota.parse_manifest(good)
        self.assertEqual(parsed['version'], '1.2.3')
        self.assertEqual(parsed['images'][0]['size'], 6)
        for bad in [good.replace('xImage', '$(touch sentinel)'), good.replace('xImage', '../escape'), good.replace('img_size=6', 'img_size=0'), good.replace('img_size=6', 'img_size=+6'), good.replace('img_size=6', 'img_size=999999999999'), good + 'unexpected=1\n', good.replace('img_size=6', 'img_size=6\nimg_size=6'), good.replace('img_type=kernel', 'img_type=unknown'), good.replace('ota_version=1.2.3\n', ''), good.replace('img_name=xImage\n', ''), good.replace('img_md5=' + 'a'*32, 'img_md5=oops')]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ota.parse_manifest(bad)


if __name__ == '__main__':
    unittest.main()
