# Published board bootloader review — offline, 2026-10-15

## Outcome and scope

The actual published **1.3.3.5** ZIP member `images/u-boot-with-spl-mbr-gpt.bin` contains a parseable protective MBR/primary GPT, an Ingenic SPL, and a separate raw U-Boot image. Static recovery advances the bootloader gap beyond strings: the SPL's eMMC selector, paired RTOS/kernel choice, rootfs command-line choice, legacy image-header parsing, and direct Linux handoff are recovered with instruction and decompilation evidence.

**This does not identify the installed 1.3.3.46 bootloader.** No installed bootloader hash, ROM policy, fuses, current selector, current GPT, or runtime boot was acquired. All device contact remains paused. No SSH, API, network, serial, hardware access, vendor execution, key-file reads, device identity/calibration reads, or GPT-backup reads occurred. Merely naming `sn_mac` in a public partition table is not reading its contents.

This review supplements, not rewrites, prior `ota-review.md` F07: absence from its bounded extracted directory did not mean absence from the complete archive. Generic `firmwares/x2000/uboot.bin` and `spl.bin` are different-role flash-tool artifacts; neither was substituted for this board image.

## Identity and extraction

- Archive: sibling `../work/firmware_1.3.3.5/CR4CU220812S11_1.3.3.5.ingenic` (ZIP).
- Archive SHA-256: `b43382d5ef47c457d67caab83b185720b41f738f4653f4f6a0aa758cb9c39546`.
- Exact board member: **212,296 bytes**, SHA-256 `1ccac1a13a8c3c96b718731403c6555a0d127881c7ec5923d35f7476088399eb`; ZIP CRC32 `9be3860c`.
- Also selected only `configs/x2000/x2000_mmc0_lpddr3_linux.cfg`: 1,944 bytes, SHA-256 `55bd170d9c96461a9d11365db6af7999379ed43e9857c467ac9ad945c206fc1f`.
- Both exact member names were required to occur once; symlink entries were rejected; `ZipFile.read(ZipInfo)` checked member CRCs. Fixed output basenames, no `extractall`, no extraction of other members. New extraction directory: sibling `../work/public_bootloader_20261015_board/`.
- Vendor image/config and carved binary bytes remain outside the repository in that directory. Only dedicated analysis evidence and these reports were written inside the repository.

Evidence paths below are **repository-relative**, rooted at `evidence/public-bootloader/`, not `docs/audit-2026-10-15/evidence/`. `artifact.json` records original paths, byte counts and hashes.

## Container and address evidence

All file ranges below are half-open.

| File range | Interpretation and evidence |
|---|---|
| `0x0000–0x0200` | Sector 0 includes `INGE` at offset 0, protective MBR type `0xee`, and `55 aa` at `0x1fe`. It is not an ELF header. |
| `0x0200–0x025c` | Primary GPT header, `EFI PART`, revision `0x10000`, 92-byte header. Stored/calculated header CRC32 both `0x96b6aad0`. |
| `0x0400–0x0980` | GPT declares 11 records of 128 bytes: **10 used and one all-zero unused**. Entry-array CRC32 both `0x0132ee29`. Remaining reserved space extends to LBA 34 / `0x4400`. |
| `0x4400–0x8c00` | SPL analysis carve. At `0x4400`, bytes `4c 50 53 4d` are LE word `0x4d53504c` (MSPL numeric magic); next word `0x24` plausibly counts 512-byte sectors. `INGE` at `0x4500` repeats the leading parameter/header block and length `0x4800`. `0x24 * 512 == 0x4800`; exact vendor header specification is not available, so the count-field interpretation is an inference. |
| `0x4c00` | SPL executable entry, after the wrapper/header area. LE MIPS instructions `lui t0,0x40; ori t0,t0,0xfc04; mtc0 t0,Status`. |
| `0x8c00–0xa400` | Verified all-`ff` padding, not another executable. |
| `0xa400–0x33d48` | Raw main U-Boot carve: startup/code, strings, tables and relocation-like data, then trailing padding. **Not all code** and no legacy uImage wrapper was found for this main image. Last non-`ff` byte ends at `0x33c9c`. Exact linked section boundaries remain partially unresolved. |

`layout.json`, `spl-partition-table.json`, and `validation.json` retain the parse and checks. CRC success is integrity of those structures, not authenticity or proof of an entirely valid disk: GPT `alternate_lba` and `last_usable_lba` both declare `15269887`, overlapping the declared backup-header location. There is no backup GPT in this short artifact; none was opened elsewhere. The geometry is published metadata, not measured installed media.

### Architecture and load mappings — not filename guesses

- **MIPS32 little-endian** is supported by decoded COP0/cache/startup instructions, coherent absolute jumps, data pointers and string references; public build strings corroborate Ingenic XBurst2 X2000-V12 / halley5. The displayed compiler/toolchain strings alone were not the basis of import.
- SPL mapping: `VA = file_offset - 0x4400 + 0xb2401000`; executable entry `0xb2401800`. The raw entry jump at file `0x4c40` decodes to `0xb2401ca4`; literals such as VA `0xb2404f34` resolve exactly to file `0x8334`, `ota:kernel2`. Its 11-row name/start/count table at VA `0xb2405108` / file `0x8508` resolves correctly and agrees with every used GPT partition. These corroborate the SRAM mapping; no arbitrary raw-image base was used for policy claims.
- Main mapping: `VA = file_offset - 0xa400 + 0x80100000`; entry `0x80100000`. Startup contains `lui t0,0x8010` at entry `+0x24`; SPL fallback explicitly sets load and entry `0x80100000`. Main string-base cell VA `0x8012786c` contains `0x80120000`; its offsets resolve to the actual `verify` and legacy-image diagnostics. Banner at file `0x307cc` maps coherently to `0x801263cc`.
- SPL and main banners say U-Boot 2013.07, built Jan 11 2024 18:54:08. These are self-reported public build strings, not installed identity or source/build provenance.

## Partition layout: code-backed, not the bundled writer defaults

SPL `FUN_b2403fd4` iterates **11 rows, stride 12** (name pointer, starting sector, sector count); it does not consult the current GPT in this lookup. The rows are `xboot` plus the ten used GPT partitions. Table names/pointers/bounds were decoded before interpreting consumers.

| Name | Start byte | Size bytes | GPT ordinal |
|---|---:|---:|---:|
| xboot | 0 | 1048576 | not a used GPT record |
| ota | 1048576 | 1048576 | 1 |
| sn_mac | 2097152 | 1048576 | 2 |
| rtos | 3145728 | 4194304 | 3 |
| rtos2 | 7340032 | 4194304 | 4 |
| kernel | 11534336 | 8388608 | 5 |
| kernel2 | 19922944 | 8388608 | 6 |
| rootfs | 28311552 | 314572800 | 7 |
| rootfs2 | 342884352 | 314572800 | 8 |
| rootfs_data | 657457152 | 104857600 | 9 |
| userdata | 762314752 | 7055867904 | 10 |

The selected writer config says `policy0` board boot image at offset 0, which agrees with the combined-container role. But its enabled kernel/rootfs offsets `0x100000`/`0x900000` **do not agree** with this image's GPT/SPL table; its disabled second-slot/OTA offsets also differ. Treat it as ancillary build/writer metadata, not authoritative installed or board-image partition layout. Its `security_enable=0` and `security_burnkey=0` are configuration values only, **not measured efuse/ROM secure-boot state**. No security key members were read.

## Recovered boot policy

Primary evidence: `evidence/public-bootloader/spl/decompiled.c`, `spl/instructions.tsv`, `spl/references.tsv`. Function names are analyst/Ghidra names, not original source symbols.

### Selector, paired images and root filesystem

`FUN_b24030b8` calls `FUN_b24038fc`. The latter initializes eMMC, looks up `ota` using the static table, reads **one 512-byte sector** to `0x80100000`, obtains the length of literal `ota:kernel2`, and calls `FUN_b2404668`, a bounded string comparison. A match of that prefix selects `rtos2`; otherwise it selects `rtos`. The comparison length comes from `strlen`, so matching the prefix does not require the following byte to be a NUL. Code anchors: `0xb24039ec–0xb2403a6c`.

The selected RTOS first sector is checked for tag `0x534f5452` at header offset 8 and a strictly increasing load interval at offsets `0x10`/`0x14`; it is then loaded. Bad/missing RTOS cases lead to diagnostic/halt loops, not a recovered automatic alternate-slot attempt. The function also contains an ancillary partition-data load into RTOS memory; no device data was acquired and those values were not analyzed. The RTOS payload itself is outside this bootloader-only semantic trace.

After the RTOS handling, SPL rereads the `ota` sector, applies the same prefix comparison, and selects `kernel2` on match or `kernel` otherwise. An instruction at `0xb2403d20` sets the second-slot flag to 1. That flag otherwise starts from the successful RTOS table lookup result (zero), confirmed by delay-slot instruction at `0xb2403a24`. Code anchors: `0xb2403b90–0xb2403d24`.

The returned command-line pointer is selected by that flag at `0xb2403d70–0xb2403da8`:

- primary: `root=/dev/mmcblk0p7;rootwait rootfstype=squashfs ro`, with `init=/linuxrc`;
- secondary: `root=/dev/mmcblk0p8;rootwait rootfstype=squashfs ro`, with `init=/linuxrc`.

These correspond to the parsed rootfs/rootfs2 GPT ordinals. Later `FUN_b24043c0` replaces the semicolon introducing `;rootwait` with a space; memory/display placeholders are also adjusted before handoff. This is code-backed selection, not merely two strings found nearby.

**Failure-handling limitation:** both selector read return values are discarded before comparison. The full kernel read result is also discarded. The initial one-sector kernel read is checked only for a negative result; `FUN_b2403724` returns a completed-sector count (including zero on transfer failure), except a zero requested count returns -1. These sites therefore do not demonstrate successful reads. Static recovery cannot establish which bytes would remain in the staging buffer after a hardware error.

### Kernel header and direct handoff

At `0xb2403d24–0xb2403d6c`, SPL reads the selected kernel's first sector to `0x800fffc0`, clears byte 63, and calls `FUN_b2402fec`. That function recognizes big-endian legacy magic `0x27051956`, extracts load, entry and size, and records the OS field. If bit 0 of the runtime flag at `0xb240570c` is clear, it uses `load - 64` and `size + 64`; if set, it uses `load` and `size`. This review did not fully resolve that flag's initialization on every entry path. Nonmatching magic falls back to raw-image parameters: load/entry `0x80100000`, size `0x60000`, OS/type marker `0x11`.

The requested full read rounds the recorded byte size up to sectors. `FUN_b24030b8` checks OS value 5 and, for that Linux path, adjusts command-line parameters and calls `FUN_b2402f84`. The latter sets an argument-vector area at `0x80000800`, performs cache handling, and calls the parsed entry point with `(2, argv, 0)`. The **Linux fast path transfers from SPL directly to the kernel**, rather than proving main U-Boot's generic `bootm` checks are used. This review did not parse the separate published kernel or observe a boot, so whether its exact header takes this branch remains a separate gate.

### Authenticity and rollback: bounded conclusions

- In the traced SPL selector → kernel-header → full-read → Linux-entry path, the recovered checks are prefix comparison, legacy magic/field extraction, OS selection and the noted RTOS tag/range checks. **No header CRC, payload CRC, cryptographic signature verification, version-floor comparison, retry counter, success acknowledgement, or alternate-slot retry was recovered in that path.** This is a bounded control/data-flow conclusion, not an absence-of-strings assertion and not a proof that all ROM/RTOS/recovery paths lack such policies.
- `ota:kernel2` chooses paired second RTOS/kernel/rootfs images; there is no recovered automatic rollback state machine in this path. Primary choice on prefix mismatch is selector interpretation, not proof of recovery from a failed image. Durability/atomicity of selector updates and userspace boot-success behavior are not established here.
- Main U-Boot **does contain separate legacy-image checks** in `FUN_801022dc`: magic, header checksum via `FUN_8010a75c`, and a conditional data checksum via `FUN_8010a7dc`. The header helper zeros the header checksum field and checks a 64-byte CRC; the data helper checks the payload against its header CRC. The `verify` setting is interpreted by `FUN_80109568` (missing value returns -1/nonzero; first character 1/y/t is true). These are CRC integrity checks, **not publisher signatures**. Their existence must not be projected onto SPL's direct Linux path.
- Mask-ROM/efuse authentication, provisioning, signed-image formats elsewhere, RTOS enforcement, installed bootloader policy and actual enforced downgrade protection remain unknown. Public writer defaults cannot close those gaps.

## Analysis method, checks and limitations

Existing Ghidra 12.1.4 headless and JDK 21.0.12.1+1 only; fresh unique projects, `MIPS:LE:32:default`, explicit mappings/entry seeds, max 2 CPUs, 240-second analysis and 420-second process limits, deleted temporary projects. SPL was a successful small export before main U-Boot. No shared REA session was touched.

Exports: **71 SPL functions and 454 main U-Boot functions**, each with completion flags, instructions and references. These counts are exported candidates, not an exhaustive true-function count. Main candidate `0x80128238` produced a p-code constructor error at `0x8012989c` despite a completed flag, in a table/relocation-like tail area; do not treat it as reliable recovered code. Raw imports can misclassify data or omit indirect targets; inferred prototypes/return values are imperfect. Critical selector arguments, delay slots and flag-setting were checked against instruction exports. Exact original source, linker map, complete main section separation, vendor header specification, reset-ROM path, alternate recovery dispatch, and RTOS semantics are not fully recovered.

`verify_analysis.py` ran against the extracted exact artifact and returned `checks_passed: true`: digest/length, GPT CRCs, unused GPT entry, ten GPT/SPL-table matches, carve hashes, startup opcodes, address/string mappings, padding and critical exported semantic seeds. `validation.json` contains results and tool-launcher/JVM hashes. Logs and commands retain tool/version provenance and warnings.

## Evidence and remaining gates

Dedicated repository files:

- `evidence/public-bootloader/artifact.json`: exact archive/member identities.
- `evidence/public-bootloader/layout.json`, `spl-partition-table.json`, `validation.json`.
- `evidence/public-bootloader/boot-strings.json`: filtered boot-code question inventory, not a policy proof or unrestricted string dump.
- `evidence/public-bootloader/PublicBootExport.java`, `verify_analysis.py`: export/check sources.
- `evidence/public-bootloader/{spl,uboot}/{command.json,headless.log,functions.tsv,decompiled.c,instructions.tsv,references.tsv}`: standalone analysis records, not REA Evidence IDs.
- `docs/audit-2026-10-15/public-bootloader-gaps.json`: machine-readable gates.

**Closed for this published artifact:** exact-member acquisition/hash, container/primary-table parsing, coherent architecture/mappings, code-backed selector/paired-slot/rootfs mapping, and bounded SPL direct-boot checks.

**Still open:** installed 1.3.3.46 bootloader identity; actual ROM/fuse trust chain; kernel-header binding to this fast path; complete recovery/rollback behavior including RTOS/userspace; full indirect/code coverage and linked section reconstruction; runtime read-failure behavior and hardware validation. These require additional explicit offline targets or renewed owner-authorized acquisition, not contact while the pause remains in effect.
