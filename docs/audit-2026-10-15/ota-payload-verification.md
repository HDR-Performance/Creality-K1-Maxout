# Offline OTA payload verification — 2026-10-15

## Result and scope

**Both saved OTA payload sets passed.** Independently extracted with py7zr 1.1.4, then verified and reconstructed with the new standard-library-only verifier: **6 images, 261 chunks, 271,512,280 payload bytes**. All six reconstructed SHA-256/length pairs match independent references: the V1.3.3.5 Ingenic ZIP entries and the existing V1.3.5.19 image files. All six computed whole-image MD5 values also equal their manifest seeds; that is an additional observation, not a publisher-signature decision.

This was entirely local/offline. No printer connection, SSH/API/serial/device operation, firmware execution, vendor script sourcing, vendor executable invocation, or shared REA state change occurred. Only new verifier/tests, this report, dedicated evidence and scratch/work artifacts were created. No commit was made. Vendor extracted content and reconstructed images remain under `../work/ota-payload-independent-2026-10-15/`, outside the distributable repository.

## Implementation contract

`tools/verify_ota_payloads.py` takes the **package directory containing `ota_config.in`**, not the archive itself. It has no third-party dependencies and no subprocess/network client calls. It:

- Parses config and manifest as ASCII assignments, never shell. Requires one literal `current_version`, a matching required `ota_version`, and ordered complete `img_type`, `img_name`, `img_size`, `img_md5` records. Rejects unknown/out-of-order/duplicate fields and duplicate image types/names. Supports only kernel/rootfs/rtos. Accepts literal dotted numeric versions, not executable version expressions.
- Rejects traversal/separators/metacharacters, trailing dots and Windows reserved image names. Rejects UNC/URL input/output spellings before filesystem reads. Uses local regular files only; rejects symlinks, NTFS reparse points/junctions in file ancestors, nonregular files and hardlinks.
- Bounds config/manifest/marker reads to 64 KiB, MD5 lists to 330,000 bytes and 10,000 lines, individual chunks to 1 MiB, and declared image sizes to positive decimal values at most 1 GiB. These are verifier policy limits, not recovered flash geometry.
- Requires the version marker as a regular file, but does **not** treat marker contents as a signature.
- Requires a nonempty list of exact lowercase 32-hex MD5 lines. Uses the manifest seed to select `ota_md5_<name>.<seed>` and `<name>.0000.<seed>`. For each zero-based four-digit index, verifies the chunk digest against that list line and uses the **computed previous chunk digest** as the next filename suffix.
- Requires every listed chunk, rejects empty/oversized chunks, requires **exact total bytes**, and rejects all unexpected top-level or payload entries, including trailing/orphan chunks. It does not accept the vendor shell's `total_size >= img_size` stopping rule.
- Computes whole-image SHA-256 and MD5. Reports seed and computed whole-image MD5 separately: seed equality is not a required shell-chain invariant or an authentication claim.
- Performs all validation before optional reconstruction. Output is a newly created directory outside the input package; it never merges with/overwrites existing output. Re-reads and rechecks chunks while writing, reads reconstructed files back for SHA-256 agreement, and removes its newly created output tree on reconstruction failure.

The workspace must be quiescent and trusted at the directory/OS layer. This is **not a race-proof sandbox** against concurrent path replacement, nor a detector of remotely mounted storage disguised as a local drive. No mount/device discovery is attempted. It does not validate SquashFS contents, image bootability, partition capacity, update compatibility, selector commits, readback from flash, rollback or recovery.

## Inputs and independent extraction

| Saved archive | SHA-256 | Members |
| --- | --- | ---: |
| `../work/firmware_1.3.3.5/CR4CU220812S11_ota_img_V1.3.3.5.img` | `fad36835c965079ab37de8dcf7d6db520c3f7a306c585b7a764cf40712a6d20a` | 135 |
| `dumps/CR4CU220812S11_ota_img_V1.3.5.19.img` | `285e98c661c1eab2fe06ff58df31b1e004ef780f5e07254c13066281c7f87c1c` | 142 |

The independent reader reproduced the already recovered archive-key derivation using public board metadata and host OpenSSL, kept the generated key only in process memory, and did not print/persist it. No vendor program was used. Before py7zr extraction, the helper checked all member names, case-folded duplicates, directory/regular-file types, link/reparse flags, per-entry and aggregate extraction-size limits. Extraction used fresh `../work/` directories. Afterwards each extracted entry was checked for expected type/size and every regular file SHA-256 was recorded in [extraction.json](evidence/ota-payload-verification/extraction.json). No vendor bytes are stored in this evidence subdirectory.

The earlier parent's [archive decryption verification](evidence/ota-offline-decryption-verification.json) separately records successful header decryption and full `testzip()` results. This pass actually extracted and checked the local chunk payloads independently rather than reusing existing reconstructed files.

Reproduction helpers retained as analyst-authored source, not firmware:

- [k1_ota_extract_independent.py](evidence/ota-payload-verification/k1_ota_extract_independent.py): fresh extraction and entry hashes; rerunning intentionally refuses its already-existing output directories. Uses cached `uv run --offline --with py7zr` and the profile scratch uv cache.
- [k1_ota_compare_independent.py](evidence/ota-payload-verification/k1_ota_compare_independent.py): independent reference hashes; ZIP members streamed through Python `zipfile`, not extracted/executed.
- [k1_ota_final_evidence.py](evidence/ota-payload-verification/k1_ota_final_evidence.py): final CLI read-only rechecks, source hashes and programmatically aggregated totals. Helpers use this investigation's absolute local paths.

## Exact image results

| Version | Image | Verified bytes | Chunks | Reconstructed SHA-256 |
| --- | --- | ---: | ---: | --- |
| 1.3.3.5 | xImage | 4,083,776 | 4 | `79f20718b8b35fd578423203b4f740ce28e961eee28c9b4bf6ce555bf795f47f` |
| 1.3.3.5 | rootfs.squashfs | 127,692,800 | 122 | `7d00936f0392c1020c47989398994280b0c4dd820c59fe08eb26c2ed6aa10e48` |
| 1.3.3.5 | zero.bin | 452,408 | 1 | `ea0695d6c50660b6db7e9821f2f57e89559453aa69da6976c6d00a9a285132f9` |
| 1.3.5.19 | xImage | 4,083,776 | 4 | `7bb634a415716ae8699e78ebb7035e5dfc85e6a13e0df7bf727bf0011ecd04f4` |
| 1.3.5.19 | rootfs.squashfs | 134,684,672 | 129 | `757bd81ff2bf7e5df33de92a9dffa7b4c776c0014293c8821be75cef8a2efef3` |
| 1.3.5.19 | zero.bin | 514,848 | 1 | `b76a3f4aed6cf234d829fef367118a074290522ae25cfde2ba3e18d4b6bd634b` |

Full MD5 list/chain results and per-chunk sizes/digests:
[real-1.3.3.5.json](evidence/ota-payload-verification/real-1.3.3.5.json),
[real-1.3.5.19.json](evidence/ota-payload-verification/real-1.3.5.19.json).
Both reconstruction CLI invocations returned exit 0. The final source was then run again on both real inputs without writing images; exit 0, empty stderr, and parsed output identical to the reconstruction-run evidence: [final-summary.json](evidence/ota-payload-verification/final-summary.json).

Independent comparisons in [comparisons.json](evidence/ota-payload-verification/comparisons.json) found exact size/SHA-256 equality for:

- V1.3.3.5 reconstructed xImage/rootfs.squashfs/zero.bin versus `images/xImage`, `images/rootfs.squashfs`, `images/zero.bin` streamed directly from `../work/firmware_1.3.3.5/CR4CU220812S11_1.3.3.5.ingenic` (ZIP; 142,951,851 bytes; SHA-256 `b43382d5ef47c457d67caab83b185720b41f738f4653f4f6a0aa758cb9c39546`). Target entry uniqueness was checked. This archive also passed Python ZIP CRC checking. The previously sparse `ingenic_extracted` directory was **not** treated as a complete archive inventory: the actual archive contains all three comparison images and additional boot-related entries.
- V1.3.5.19 reconstructed images versus `dumps/xImage-V1.3.5.19`, `dumps/rootfs-V1.3.5.19.squashfs`, and `dumps/zero-V1.3.5.19.bin`.

These comparisons bind the bytes; they do not provide independent publisher provenance for either local reference.

## TDD and execution evidence

One tracer-bullet RED→GREEN cycle was exercised before the next slice. Dedicated `01-red.txt`/`01-green.txt` through `09-red.txt`/`09-green.txt` are under [evidence/ota-payload-verification/](evidence/ota-payload-verification/):

1. Strict literal manifest parsing.
2. Valid two-chunk chain and whole-image hash path.
3. Digest corruption and malformed/empty/blank MD5 lists.
4. Exact payload size, rejecting both undersize and oversize relative to metadata.
5. Closed inventories, version mismatch, malformed config, missing marker/chunk, wrong suffix and oversized metadata.
6. Link/reparse/ancestor rejection and reserved names.
7. Validated reconstruction, refusal to overwrite, no output for invalid input.
8. Real subprocess CLI success JSON and nonzero rejection JSON.
9. Offline path rejection before any input read (a deliberate filesystem-access tripwire prevents even a failing RED test from contacting a share).

Core parsing, chain validation, size checks, reconstruction and CLI tests use real local files, hashes and processes. The only mock is the negative remote-path I/O tripwire, not validation or digest behavior. Windows denied true symlink creation with WinError 1314; the test therefore created **real NTFS hardlinks and directory junctions** to exercise file-link, payload-directory and package-ancestor rejection. Actual POSIX/Windows symbolic-link creation was not exercised on this host; the implementation explicitly rejects `S_ISLNK` as well as reparse flags. The initial CRLF fixture/config regression was fixed before the retained green result. Final fixtures are directed into the active profile scratch directory.

Final complete Python discovery, Python 3.14.7 on Windows:

```text
python -m unittest discover -s tests -p 'test_*.py' -v
...
Ran 10 tests in 5.610s

OK
```

Exact output: [final-unittest.txt](evidence/ota-payload-verification/final-unittest.txt). No skipped tests or warnings. The unrelated shell provisioning test was not executed; this result is the full Python discovery batch, not a claim about hardware or all repository scripts.

## Usage

From the repository root, verification only:

```bash
python tools/verify_ota_payloads.py ../work/ota-payload-independent-2026-10-15/1.3.5.19/CR4CU220812S11_ota_img_V1.3.5.19
```

Optional reconstruction uses a **new** output directory whose parent already exists:

```bash
python tools/verify_ota_payloads.py ../work/ota-payload-independent-2026-10-15/1.3.5.19/CR4CU220812S11_ota_img_V1.3.5.19 --reconstruct ../work/ota-payload-independent-2026-10-15/rebuilt-1.3.5.19
```

The displayed reconstruction destination already exists from this successful investigation; rerunning it intentionally fails rather than overwriting. Successful output has `status: verified` and `publisher_authenticity: not assessed`; rejection is JSON with exit 1.

## Integrity is not authenticity

Archive encryption/decryption, container CRCs, MD5 chunk chains, matching whole-image MD5 seeds and local SHA-256 equality establish the algorithmic consistency and byte identity described above. **None is a verified publisher signature.** This tool has no trusted publisher public key, signature parser or trust-policy decision. It does not prove that no signature mechanism exists elsewhere in proprietary tooling or the boot chain, and it does not approve flashing, downgrade policy, slot compatibility or recovery.
