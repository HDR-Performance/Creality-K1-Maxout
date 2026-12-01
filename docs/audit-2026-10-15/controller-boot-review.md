# Offline controller and boot-boundary review — 2026-10-15

## Scope and result

**The native host update protocols are now substantially recovered; board-side erase/address/authentication and SoC bootloader policy are not.** This is static evidence, not flash approval, boot validation or a recovered controller bootloader.

No printer communications, SSH/API/serial access, hardware operations or vendor executable execution occurred. No packages were installed; the parent's REA session and K1Export.java were untouched. Backup reads were strictly p3–p6 and boot0/boot1 gzip images. p2, p9, GPT dumps, credentials, identity stores and calibration were not opened. No device IDs, keys or calibration values are reported.

Evidence roots: **A** = `dumps/active-1.3.3.46/rootfs`; **E** = `docs/audit-2026-10-15/evidence/controller-boot`. Ghidra addresses below are virtual addresses, not file offsets. `E/artifact-parse.json` retains hashes, structured image parsing and comparisons; `E/verification.json` retains tool identity, evidence digests and offline serializer arithmetic tests. Decompilation and instruction listings are retained separately for both binaries. These are standalone Ghidra outputs, not REA Evidence IDs.

## 1. mcu_util: actual transport and state machine

Analyzed `A/usr/bin/mcu_util`, SHA-256 `d984f1a51ff9149a8971f9a3d3d0db13f81772c8122dd24b53b4d160f223cd03`, ELF32 little-endian MIPS. Ghidra initially missed main and both pthread entrypoints. Following `__libc_start_main` at `0x00400d90` and `pthread_create` in main recovered main `0x00400a50`, receive `0x00400f50` and send `0x00401518`. Final export: 15 non-thunk functions, all decompiled; this is not an all-code proof.

### Serialization and checks

`0x00400f20` calculates **C8(data) = (~sum(data)) & 0xff**. This is an additive complement, not CRC, signature or MAC. Commands are state-dependent byte sequences; there is no universal Klipper-style length/sequence/CRC/sync envelope here.

| Phase | Host bytes / receiver requirement | Evidence |
|---|---|---|
| Handshake (`-c`) | Send single `75`; accept first reply byte `75`, no checksum on this branch | send state 1; receive state 2 |
| Version (`-g`) | Send `00 ff`; verify C8 of first 25 reply bytes against byte 25; print sanitized 25-byte version | send 3; receive 4 |
| Sector size | Send `03 fc`; require `[size_byte, C8(size_byte)]`; host uses `size_byte << 10` bytes per file read | send 5; receive 6 |
| Update request | Send `01 fe`; require reply `75 8a` | send 7; receive 8 |
| Image length | Send 4-byte little-endian file length followed by C8 of those 4 bytes; require `75 8a` | send 9; receive 10 |
| Image data | Raw file chunks of at most returned size × 1024, each followed by C8; no chunk index or flash address is serialized | send 11; receive 12 |
| Start application (`-s`, also end of update) | Send `02 fd`; require `75 8a`, then app-run terminal state | send 13; receive 14 |

`-u` begins at sector-size negotiation, **not** the handshake/version states. Startup scripts perform handshake separately; see `interfaces-review.md` for `S13mcu_update` invocation and image-selection semantics. Update consumes the complete `.bin` from offset zero with no host-side image-header parsing, signature, board-ID validation or whole-image digest comparison in the traced main/send/receive paths. File size comes from `lseek`; its 4-byte representation is sent directly.

Data response handling, after validating the two-byte additive check:

- `20`: transfer-complete → application-start request.
- `1f`: no-ack → restart update-request phase and rewind the **whole file**, up to the third retry-counter increment before error.
- `21`: explicit flash-failure → error.
- Other checksum-valid values: request another file chunk. The host does not restrict this branch to one documented continue code.
- Bad data-response checksum likewise restarts the update sequence and rewinds the file; the data retry counter is not visibly reset on every successful chunk.

Version, sector-size, length and application-start checksum failures have separate retry handling. Receive uses one-second `select` intervals and exits timeout after three consecutive nonpositive select results; any read activity resets that counter. Send loop sleeps 100 ms and ignores the `write` return. At EOF the sender waits for completion in state 12; it does not manufacture a final empty block. Main returns the sender-thread result (0 success, 1 timeout, 2 error), not a flash readback digest.

### Erase/write boundary and robustness limits

**No explicit erase opcode, absolute destination address, flash-region limit or readback command was recovered in this host updater.** `01 fe` initiates an update; whether erase happens then, after length, or per block belongs to missing board bootloader implementation. Sector-size negotiation alone does not identify flash geometry or reserved bootloader size. Rewinding/restarting is not proof that partially written flash is recoverable.

The receiver checks fixed offsets without a preceding minimum `read`-length test in the recovered function, and does not accumulate arbitrary serial fragmentation into a validated frame. Returned sector size is used directly for the stack-buffer read; there is no visible host-side upper bound before `read(fd, buffer, size_byte << 10)`. These are static robustness concerns, not demonstrated exploits or observed device failures. Ghidra's small named local arrays do not represent true stack-buffer bounds; do not derive a precise overflow threshold from those inferred types.

## 2. laser_ota_util: framed transport and image container

Analyzed `A/usr/bin/laser_ota_util`, SHA-256 `d9e59c3ae903fee511c0debb0dcfbe10a4bdc3ba9e1d1f103f01686defe90c8d`, ELF32 little-endian MIPS. Main is `0x00400e00`; serializer `0x00401edc`; receiver `0x004019f0`; upgrade routine `0x004033f8`. Final export: 53 non-thunk functions, all decompiled.

### Concrete frame

Serializer constructs:

```
af ff | uint16_le(payload_bytes + 2) | source=01 | command_u8
      | payload | uint16_le((-sum(all preceding frame bytes)) & 0xffff)
```

Total size is payload + 8. The checksum is the two's-complement negative **byte sum**, stored as a 16-bit value; it is not the sum of 16-bit words. Receiver scans for `af ff`, expects source `02`, the requested command byte, payload length = length field minus 2, and validates the same checksum. It reads in up-to-1024-byte pieces using a 10 ms select helper, accumulating into a caller-sized temporary receive buffer; it parses accumulated data when a later read is nonpositive. This is not Klippy byte-03 IPC or the motion-board boot protocol. Packet bounds/fragmentation correctness is not exhaustively established.

Observed wrappers and main/upgrade call sites establish:

| Command | Host request / role | Anchor |
|---|---|---|
| `55` | Empty; query module initialization; main requires returned first payload byte zero | `0x0040248c`, main |
| `03` | Empty; current software version, main consumes first three returned bytes | `0x004021b8`, main |
| `10` | Empty; enter OTA mode; first reply payload byte must be zero | `0x004024b8`, upgrade |
| `19` | Image **payload** size in 3 little-endian bytes, excluding 24-byte header; reply status zero | `0x004024e4`, upgrade |
| `1a` | Two-byte little-endian block index followed by up to **1000** file bytes | `0x00402524`, upgrade |

For command `1a`, status 0 advances byte count and index; status 1 seeks backward by the just-read chunk and retries the same index (no visible bounded retry counter there). Status 3 is failure. **Statuses 2 (transfer finished), 4 (writing flash) and 5 (write finished/restarting) all return host upgrade success=1 immediately.** Therefore the shell's success=1 cannot be interpreted as proof that durable programming/restart finished. Merely reaching EOF without a terminal response is treated as failure. No post-upgrade readback/version verification is visible on this route.

Main compares `atoi` of the filename substring following `-V10` and before the last hyphen against only the third current-version byte. It upgrades only if that filename number is greater; otherwise returns 0. This is a filename policy, not signed anti-rollback metadata or a comparison of the complete image version. `laser_status.sh`'s 0=no-update / 1=updated interpretation is consistent with this native code, but overstates durable completion for statuses 2/4.

### Image semantics independently tested

`A/usr/share/laser/fw/3D-CONTOUR-WQ-V1013-O.bin` is 1,148,056 bytes:

- Offset 0: LE16 magic `aaaa`; offset 2: LE16 header length 24.
- Offset 7: type byte 1; offsets 8–23: 16-byte expected MD5.
- Offset 24 onward: 1,148,032-byte payload. Fresh Python MD5 of this payload **matches** header bytes 8–23.

These offsets are derived from the upgrade routine's 24-byte fread and field use and corroborated against the packaged bytes, not guessed from the filename. The MD5 field is integrity metadata, not publisher authenticity. Fields at offsets 4–6 were not assigned semantics. Native short-read checks use negative-result tests rather than exact expected-length equality; the positive validation here is for this complete packaged file only.

An additional authentication-looking helper exists at `0x00402a80`, using command wrappers `a0`/`a1` and digest functions. The recovered main/OTA path does **not** call that helper, and the instruction export contains no direct `jal` to `0x00402a80`. That bounded observation does not rule out indirect invocation, module-side policy, other processes or boot ROM checks. No challenge values or derived keys were acquired or emitted. It does not establish signed firmware verification.

**Erase ranges, destination addresses, internal boot stages, image decoding and module-side integrity/authenticity remain unknown.** Host `10`/`19`/`1a` conveys mode, length and indexed data, not an exposed memory map.

## 3. SoC boot/kernel/RTOS artifact comparison

All six freshly decompressed allowlisted backup hashes match their entries in the previously captured `evidence/live-block-runtime-overlay.json`. This binds these saved bytes to that historical acquisition, not current hardware state. No new live check was performed.

### Kernel pair: structured uImage validation

Both p5 and p6 are 8,388,608 bytes. Their offset-zero legacy uImage headers independently validate header CRC32 and payload CRC32. Both declare `Linux-4.4.94`, OS=5 (Linux), arch=5 (MIPS), type=2 (kernel), compression=0; payload size is 4,083,712 bytes and load/entry are both `0x80f00000`. A compression=0 wrapper does not rule out an internally self-extracting payload.

**The slots differ despite identical version labels and sizes:** 1,058,250 bytes differ across p5/p6, including different header CRC/timestamp/data CRC and payload bytes. Fresh `dumps/xImage-V1.3.5.19` matches the first 4,083,776 bytes of p5 exactly, and the rest of p5 is zero. It does not match p6. Thus a directory named `maxout_backup_1_3_3_46` must not be interpreted as proving every inactive-slot component is release 1.3.3.46. This comparison does not prove the package was booted or how it got there.

### RTOS pair: distinct SoC-side image, not serial MCU firmware

p3/p4 are each 4,194,304 bytes. Both have `RTOS` at offset 8 and LE32 value 1 at offset 12. Their first LE32 is `0x10000008`, compatible with a MIPS branch over an embedded header; offset 16 is `0x86000000`, while subsequent pointer-like words differ. These are structured/header and instruction-encoding observations, **not** a fully decoded RTOS ABI or verified load contract. No RTOS brand/version was established by the bounded marker scan.

The pair differs in 432,830 bytes, first difference at offset 20 and last at 544,505. `dumps/zero-V1.3.5.19.bin` (514,848 bytes) matches p3's prefix exactly but not p4. **p3 has nonzero bytes beyond that packaged image's end**, up to offset 544,505; p4's bytes after the same package-length boundary are zero. This may be residual data from a longer prior image or a different container convention; neither explanation is proven. Do not hash a partition prefix alone and call the entire partition identical, and do not assume OTA writes clear all old tail bytes.

These RTOS artifacts are not the seven ARM motion/bed/nozzle application `.bin` files. The latter have SRAM-like initial stack words and odd flash-like reset vectors (bed `0x08003445`, GD32 main/nozzle `0x080033e1`, S06 `0x08007e9d`). Vector words support ARM/Thumb application identification but **do not establish application flash base, bootloader size or safe erase range**. Seven filenames, hashes, lengths and vectors are retained in E; their recovered application command dictionaries remain in `interfaces-gaps.json`.

### Boot areas and chain boundary

Saved boot0 and boot1 are byte-identical, 4,194,304 bytes each, and **entirely zero**. They supply no bootloader instructions to trace. This does not prove ROM boots from those eMMC hardware areas, that no bootloader exists, or that the board is unsecured. The user-area boot partition p1 was not opened under this task's narrower backup allowlist; GPT/fuse/identity information was excluded.

The evidence-backed boundary map is:

```
SoC ROM / SPL / bootloader selection and signature policy       UNRESOLVED
  -> paired SoC kernel p5/p6 and RTOS p3/p4                     PARSED / COMPARED
  -> Linux root slot + shared writable overlay                  prior source evidence
  -> S13mcu_update -> mcu_util -> serial board bootloader         HOST PROTOCOL TRACED
       -> ARM application image / Klipper command dictionary     PACKAGED METADATA PARSED
  -> laser_status.sh -> laser_ota_util -> LiDAR module updater    HOST PROTOCOL TRACED
       -> module flash / internal boot and application            UNRESOLVED
```

Prior `ota-review.md` establishes shell selector prefix behavior and shared overlay/early MCU update hazards; it does not establish actual bootloader parsing or rollback. In particular a Linux A/B slot switch cannot be assumed to roll back independently flashed controllers, and packaged controller hashes are not evidence of installed controller flash contents.

## 4. Verification and remaining gates

Offline arithmetic tests passed for four MCU command complement checks and five generated laser frame length/checksum examples. These exercise our serializer model only: no vendor target was run and no generated frame was sent. Packaged laser payload MD5, both kernel header/data CRCs, saved-backup hash correspondence and exact package/prefix comparisons were independently computed.

Ghidra 12.1.4_PUBLIC ran with two CPUs, 240-second per-file analysis limit and 420-second subprocess limit, fresh projects deleted on exit. Unresolved external library imports and unsupported runtime-copy relocations are retained in logs. Successful decompilation is not proof of correct inferred types, complete code coverage or observed execution. Helper scripts, pseudocode, instruction listings, function tables, parsing data, provenance and checks are in E; firmware bytes remain outside the report/evidence tree.

See `controller-boot-gaps.json` for explicit closure requirements. Highest priorities are obtaining authorized, identity-free bootloader artifacts; tracing board/module flash implementations and authenticity policy; decoding the SoC RTOS header/load contract and kernel payload/config; and separating transfer acceptance from durable flash success. **All live communications remain paused.** No hardware/recovery test is authorized by this report.
