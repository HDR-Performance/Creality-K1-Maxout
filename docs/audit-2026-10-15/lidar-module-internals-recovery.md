# LiDAR module internals recovered from saved packages — 2026-10-15

## Outcome and boundary

**The module's packaged firmware is available, readable, and substantially more recoverable than an opaque update blob.** Three saved release locations contain the identical `3D-CONTOUR-WQ-V1013-O.bin`. This pass recovered nested image structure, five CRC-valid component bodies, RISC-V startup code, the principal application's address mapping, its actual command dispatcher, and parts of its receive/update implementation.

**This is not a dump of installed module flash.** A package present on the printer's Linux filesystem, even an immutable-root package, does not bind its bytes to the independently flashed LiDAR module. No installed-module flash digest/readback is present in the selected code artifacts. No new device access is authorized or implied.

All work was offline. No SSH/API/network/serial contact, vendor utility execution, hardware activation, flashing, readout bypass, service changes, protected-partition reads, or identity/calibration/private-backup reads occurred. The shared parent-owned REA target was not changed. Existing REA/Ghidra-derived reports were used for host context; new module evidence comes from an independently executed Python/Capstone parser, not invented REA Evidence IDs. Original vendor bytes remain outside Git.

Evidence root **E** below is `docs/audit-2026-10-15/evidence/lidar-module-internals/`. `selected-instructions.tsv` includes both virtual addresses and original **container** file offsets. Unless qualified, image layout offsets below are **payload-relative**, after stripping the outer 24 bytes. All ranges are half-open.

## 1. Inventory and binding

| Saved location | What was actually checked |
|---|---|
| `dumps/active-1.3.3.46/rootfs/usr/share/laser/fw/3D-CONTOUR-WQ-V1013-O.bin` | Full bytes, SHA-256, outer MD5, inner CRC and five component CRCs |
| `dumps/rootfs-V1.3.5.19/usr/share/laser/fw/3D-CONTOUR-WQ-V1013-O.bin` | Same independent parse; byte digest identical |
| `../work/firmware_1.3.3.5/CR4CU220812S11_1.3.3.5.ingenic` → exact ZIP member `images/rootfs.squashfs` → exact SquashFS path `/usr/share/laser/fw/3D-CONTOUR-WQ-V1013-O.bin` | ZIP member CRC checked by `ZipFile.read`; its SHA-256 matches the saved extracted rootfs; `rdsquashfs --cat` extracted only the named firmware; identical firmware digest |

Every package copy is **1,148,056 bytes**, SHA-256:

`52b6f3b295d5208fde68051f148bfcbced4edde5e0a37af9f704d666a75c8d2b`

Its 1,148,032-byte payload SHA-256 is:

`7bba216c7ce96ff86626c5604e11b89d0928e390cf9101eb016ec18431b068e6`

The recovery archive SHA-256 is `b43382d5ef47c457d67caab83b185720b41f738f4653f4f6a0aa758cb9c39546`. Its 127,692,800-byte rootfs member SHA-256 is `7d00936f0392c1020c47989398994280b0c4dd820c59fe08eb26c2ed6aa10e48`. These exact bindings are retained in `E/recovery-archive-binding.json`; no key/security members were opened. `E/images.json` records all three package paths and parses. The older extracted firmware was written only to sibling `../work/lidar-module-internals-offline/`, outside the repository.

`E/bounded-metadata-inventory.json` also records filename/size searches in the two saved release `usr` trees, the partial `dumps/live-1.3.3.46` acquisition, the saved printer snapshot and independent OTA-analysis work tree, with excluded path tokens pruned. A partial live-root filename scan finding only a host updater **does not establish absence from the immutable release root**: the exact immutable path above exists. The incidental old public filename listing is a pointer only; no public listing was treated as payload, original source, or installed-module proof.

### Related artifacts are not interchangeable

`E/related-artifacts.json` freshly hash-binds:

- Host `laser_ota_util`, `laser_power.sh`, `laser_status.sh`, `cx_ai_middleware`, and `lidarCalib`.
- The seven packaged ARM motion/bed/nozzle application `.bin` files: **not LiDAR firmware**.
- The saved public board `u-boot-with-spl-mbr-gpt.bin` and its SPL/U-Boot analysis carves: **printer Ingenic/MIPS SoC boot code, not LiDAR boot code**.

The recovery ZIP's `images/zero.bin`, `images/xImage`, and board boot image are metadata-inventoried separately. Earlier `controller-boot-review.md` and `public-bootloader-review.md` establish those host-SoC/board roles. They must not supply an assumed LiDAR chip, flash map or boot policy. No private partition backups were opened to extend this inventory.

## 2. Outer wrapper, nested header, and components

### Independently validated structure

1. **Outer 24 bytes:** LE16 `0xaaaa` at container `0`; LE16 header length 24 at `2`; type byte `1` at `7`; expected MD5 at `8..23`. Fresh MD5 of everything after byte 24 matches. This corroborates the host updater's header interpretation in `controller-boot-review.md`.
2. **Inner 96-byte header:** BE32 `0x00550000` at payload `0`, BE32 CRC32 `0x4de51568` at `4`, BE32 body size `0x118420` at `8`. Body size equals payload length minus 96; CRC32 over `[0x60, end)` matches. BE32 `0x5566` at `0x0c` and `0x28000064` at `0x10` are retained **without inventing chip/version semantics**.
3. Five component headers begin `dc 01 fc <id>`. Each has a 64-byte header, BE32 declared body length at `+4`, BE32 CRC32 at `+16`, and an additional BE32 field at `+24`. CRC covers the body rounded **up to 32 bytes**, including zero padding. Testing only the unrounded length fails for IDs 0 and 2; alignment is material, not cosmetic.

| ID | Header offset | Declared body length | CRC-covered body range | CRC32 | Header `+24` |
|---:|---:|---:|---|---|---:|
| 3 | `0x960` | `0x2fc0` | `[0x9a0, 0x3960)` | `8a42518a` | `0x12000` |
| 1 | `0x3960` | `0x8fc0` | `[0x39a0, 0xc960)` | `8af53623` | `0x8000` |
| 5 | `0xc960` | `0xfc0` | `[0xc9a0, 0xd960)` | `25744196` | `0x11000` |
| 0 | `0xd960` | `0x2e14` | `[0xd9a0, 0x107c0)` | `5c66c984` | `0` |
| 2 | `0x10fe0` | `0x107444` | `[0x11020, 0x118480)` | `e03b4e1e` | `0x20000` |

`E/images.json` contains SHA-256 for each aligned body and the corresponding original-container offsets. The large ID-2 body's SHA-256 is `7e4bced5e633d2121385aab6fdab20cfe58fd03a5f74594f5d71a24c50c73a44`.

**These checks are integrity observations, not signatures.** Header bytes `+32..63` do not equal SHA-256 of the CRC-covered body in any component. Their purpose remains unresolved; they were not labelled a key, signature, encryption IV, or authentication proof. The `+24` field is not automatically a CPU load/entry address: ID 2's value `0x20000` differs from its code's corroborated linked address.

### Device code actually parses this format

The packaged application routine at **`0x18041e1e`** requires at least 96 input header bytes. At `0x18041e68–0x18041f84` it assembles words from header offsets `0x34/0x38`, `0x44/0x48`, `0x4c/0x50`, `0x54/0x58`, calls a byte-order conversion helper, and places them into four offset/length pairs. Its caller **`0x18032adc`**, specifically `0x18032c40–0x18032ccc`, logs these pairs as **AI, application, security, custom** respectively. This is addressed code evidence, not names guessed from component ordinals.

For this package, **the pair called AI is offset `0x10fe0`, length `0x1074a0`**—exactly ID 2's 64-byte header plus aligned body. The other three pairs exposed by this updater parser are zero. Earlier nonzero top-header pairs still locate IDs 0, 1, 3 and 5, but this does not mean this particular OTA routine rewrites all five components. Do not rename ID 0 "security core" solely because its ordinal is zero, or call every bundled component an update target. Further format/boot-stage semantics remain open.

## 3. Architecture, startup and chip identification

**Observed:** the large ID-2 body is coherent little-endian **RISC-V**, decoded in **RV32 + compressed-instruction mode** with floating-point instructions. At its first instruction, container offset `0x11038`, startup clears machine interrupt/status fields through `mstatus`, `mie`, and `mcause`, initializes `gp`/`sp`, copies initialized regions, zeros a region and makes direct startup calls. The `c.flwsp`, single-precision operations, 32-bit pointer tables, and machine-CSR accesses support the RV32/embedded interpretation. This is not the host's MIPS ELF and not an ARM Cortex vector-table image.

The principal application mapping is:

```
VA = payload_offset - 0x11020 + 0x18000000
container_offset = payload_offset + 24
application entry candidate = VA 0x18000000
```

This mapping is corroborated by **actual code references**, not the header's `0x20000`: `0x18034a02` resolves the string argument to VA `0x180edafc`, which maps exactly to payload `0xfeb1c`, `cmd_start_ota`; `0x180368c0/0x180368c6` resolves the actual full command table to VA `0x180ed8ec`, payload `0xfe90c`. Handler pointers point into coherent function prologues under the same mapping. A wrong extra `0x20000` bias instead points into unrelated numerical instructions. Startup/address evidence is in `E/component-entries.tsv`, `E/selected-instructions.tsv`, and `E/table-xrefs.json`.

ID 1's body also begins coherent RISC-V startup and contains `bootm`, an SBL command-list description, flash remapping diagnostics and `Now, start to run FreeRTOS....`; it is a **strong SBL/boot-stage candidate**, not a fully recovered boot policy. ID 0 begins RISC-V machine-CSR startup as well. Their entry instruction locations are recorded, but no runtime base or ROM-to-stage transfer is asserted for them. IDs 3/5 are not presumed executable merely because they have component headers.

Safe addressed markers in `E/architecture-markers.json` corroborate FreeRTOS/`os_shim/freertos`, UART/CX3 tasks, embedded Eigen calibration paths, `GetLaserLinePoint2D` and `LaserPlaneCalibration` diagnostics. The boot-stage strings mention both 16 MB and 32 MB flash devices: **neither is a measurement of installed flash size**.

**Unresolved:** exact silicon vendor/part/core model, clock, physical RAM/flash geometry, ROM entry/authentication, complete load/relocation contract, and executable entrypoints for every component. `WQ` and version-like constants do not identify a chip. No external datasheet, silicon ID, or installed-module binding was fabricated.

## 4. Actual module-side command dispatch

**`0x18036872`** takes the command byte from frame offset `+5`. It reads a state word at **`0x10401fb8`**:

- Zero: table at **VA `0x180ed8ec`**, payload `[0xfe90c, 0xfea64)`, stride 8.
- Nonzero: restricted table at **VA `0x180ed868`**, payload `[0xfe888, 0xfe8b0)`, stride 8.

Each row has a byte ID at `+0` and a 32-bit handler pointer at `+4`. It compares against **`0xff` before checking the requested command**, so `ff` is a **sentinel**, not an exposed status command. A match loads `t1` and tail-jumps through it at `0x180368b0–0x180368b6`. Unknown commands reach diagnostics/return without a recovered matching handler. The code's index is narrowed to 8 bits; this is not a general malformed-table safety proof.

The full table contains **43 rows: 42 callable IDs plus sentinel**. The restricted table contains **five rows: `55`, `a0`, `a1`, `aa`, plus sentinel**. `E/dispatch.json` retains every addressed row, target and addressed code-label reference. This differs from the Linux middleware's 34-entry JSON-string table: these are actual numeric **module** dispatch IDs.

Representative module handlers, named using the function's code-referenced debug label:

| ID | Module handler VA | Addressed label |
|---|---|---|
| `01`, `02` | `0x1803676a`, `0x18036700` | `cmd_stream_on`, `cmd_stream_off` |
| `03`, `04` | `0x18034a3e`, `0x18034cf2` | `cmd_get_software_version`, `cmd_get_point_cloud` |
| `05`, `06`, **`07`** | `0x18036540`, `0x18036440`, `0x1803618c` | calibration, set/get point-cloud mode |
| `08`, `09` | `0x18036392`, `0x18036312` | set/get point-cloud level |
| `0a`, `0b` | `0x180361e6`, `0x180360c2` | set/get ROI |
| `0e`, `0f` | `0x18035f4a`, `0x18035eca` | set/get point-cloud coordinate selector |
| `10`, `19`, `1a` | `0x180349ee`, `0x18035790`, `0x1803568e` | start OTA, set OTA file info, transfer OTA file |
| `13`, `14` | `0x18035d4a`, `0x18035cea` | laser/LED switch |
| `15`–`18` | `0x18035bde`, `0x18035b50`, `0x18035a44`, `0x180359b6` | set/get exposure, set/get gain |
| `55`, `56`, `57` | `0x18036644`, `0x18036b96`, `0x18036998` | status, capture IR, get IR |
| `58`, `59` | `0x18035894`, `0x1803580a` | set/get watchdog time |
| `a0`, `a1`, `aa` | `0x18034b82`, `0x18034a9a`, `0x18034964` | authorization string, set key, set authorization flag |

The earlier host export's absence of wrapper `07` did **not** prove a reserved/unsupported device command; this package has a real module-side `07` row and handler. Conversely, host wrapper presence is not proof a command is currently reachable: the module has a state-dependent restricted table. The `aa` handler at `0x1803499a–0x180349b2` stores the request byte at frame `+6` into the same gate word; this establishes a state-setting path, **not** an end-to-end security assessment. No keys, challenge values, identity responses, measured calibration values or authorization material were extracted.

## 5. Device protocol and OTA state advanced beyond the host boundary

### Binary envelope is independently present on the module

The module routines at **`0x18036eb4`/`0x18036ecc`** recognize `af` and `ff`. **`0x18036ef2`** reads a little-endian two-byte length. **`0x18036f26`** computes the same 16-bit negative byte sum used by the Linux host; **`0x18036f62`** writes `af ff`, LE length, source byte `02`, and checksum. **`0x18036fbc`** reconstructs a candidate frame, validates the checksum and checks source byte **`01`** (`0x18037074–0x1803707c`). On a checksum error for command `1a`, `0x18037050–0x18037070` prepares status `1` and routes to the reply serializer. This independently corroborates direction/source/checksum semantics in the host review.

A separate nearby protocol uses **`f5 ae`**, with helpers `0x1803470a–0x18034914`. Code/path labels identify a CX3-related protocol elsewhere. **Do not merge this into the host `af ff` envelope.** It is evidence of an internal companion/control boundary, not proof of a particular FX3 chip or measured physical wiring.

### Concrete update progression

- **`10` / `0x180349ee`:** the traced body logs and constructs a zero-status reply; it does not itself call the recovered allocation/flash path. The host label "enter OTA" therefore overstates what this particular handler alone establishes.
- **`19` / `0x18035790`:** resets prior transfer state via `0x18032aa4`, assembles the three request bytes at frame `+6..+8` as LE24 length, calls **`0x18032892`**, and returns status based on that call. The callee stores length and allocates a buffer with an alignment argument of `0x20`; allocation failure returns `-1`.
- **`1a` / `0x1803568e`:** decodes the frame length, subtracts four (source/command plus block index), reads LE16 index at frame `+6/+7`, and passes data at `+8` plus the narrowed data length to **`0x18032952`**.
- **`0x18032952`:** checks accumulated bytes plus chunk length against stored total, requires exact expected block index, increments that index, copies bytes into the accumulated buffer, and returns **0** while incomplete, **1** when accumulated count equals total, or **2** on bounds/index rejection. The handler maps the rejection result to reply status **1**; on completion it invokes **`0x18032adc`** and maps its result to reply status **2** or **3**.
- **`0x18032adc`:** calls the image-header parser `0x18041e1e`, extracts/logs the four named offset/length pairs, emits status **4** through `0x18032856`, parses selected component headers via **`0x18041b5a`**, and calls **`0x18046448`** with computed destination, buffered source and component length. AI/application destination computations refer to current component/partition metadata; a constant universal erase address is not recovered.
- **`0x18046448`:** is a write boundary, forwarding destination/source/length plus a small descriptor to **`0x180471bc`**, returning length on its success path or `-1` on failure. Actual erase/program driver behavior beneath that call is not recovered here.
- Near **`0x18032ee6–0x18032f20`**, finalization is followed on the successful path by status **5**, a delay argument `0x32`, and a restart/final call. These are static call-site observations, not durable programming or successful reboot observations.

This materially narrows the old "module side unknown" gap, but does **not** close it. Full validation and return-value propagation through component parsing, flash erase/write, metadata commit, error/restart and boot selection remain to be traced. In particular, the host's acceptance of statuses 2/4/5 as success still cannot be promoted to verified durable module update. The `+32..63` component header material, ROM/bootloader policy and authenticity checks remain unresolved.

## 6. Host versus module: defensible division

| Boundary | Evidence-backed responsibility | Not established |
|---|---|---|
| Linux/MIPS host | JSON/ETX client API; middleware command validation and serial wrapper; update-file/filename policy and outer MD5; host `lidarCalib` point-cloud file geometry/result bridge | That every image/geometry/classification operation runs on the host |
| Packaged RISC-V application | Actual numeric command dispatch; ROI/exposure/gain/stream/point-cloud/image handler bodies; UART protocol checking; buffered OTA reception and selected-component write orchestration | Installed revision, full handler numerical semantics, physical capture behavior, all authorization enforcement |
| Module numerical/sensor layer | Embedded Eigen/calibration code paths and laser-line/plane-calibration diagnostics; separate companion protocol code; module image/point-cloud commands | Exact triangulation/camera model, measured calibration, sensor chip, companion chip, host/device workload split for every algorithm |
| Module boot/storage | Several structured component bodies; SBL/FreeRTOS candidate; flash-remapping/size branches; image parser and flash-write call boundary | ROM chain, enforced signing, installed flash layout/capacity, safe erase ranges, recovery/rollback guarantees |

Host `lidarCalib` recovery and first-layer classification are separate investigations. Their algorithms must not be attributed to module firmware merely because both operate on LiDAR data; conversely, this module plainly contains its own processing code and is not just a passive serial sensor.

## 7. Verification and exact remaining gaps

Real execution of `E/recover.py` with the existing isolated venv returned:

- **3 package copies, 1 unique firmware digest**.
- Outer MD5 and inner CRC success on each copy; **15 component CRC passes** (five components repeated across the three identical packages).
- **43 full-table rows / 42 callable commands**, plus the separate **five-row / four-command** restricted table.
- Independent mutation controls rejected bad outer MD5, bad inner CRC after outer-MD5 repair, and bad component CRC after inner/outer-integrity repair. These test the **analysis parser**, not vendor execution or device fault handling.
- Capstone **5.0.6**, Python/tool hashes and the final parser hash in `E/verification.json`. New static instruction exports are source-bound; no vendor code was executed or emulated.

Remaining closure gates:

1. **Installed module identity/bytes:** no source in this bounded set binds the packaged payload to currently installed module flash. A package hash, filename version or earlier host-only print observation cannot close that gap. Any future acquisition must have separate authorization and must not use readout bypass.
2. **Chip/core/flash geometry:** recover a reliable public silicon/header specification or stronger code-backed chip identification; do not infer these from `WQ`, Linux host SoC identity, component offsets or 16/32 MB diagnostics.
3. **Boot chain:** establish runtime bases and handoffs for the other executable components, ROM header policy, component-ID meaning and the role of IDs 3/5. The SBL candidate is not a recovered installed bootloader.
4. **OTA correctness/authenticity:** finish callees below `0x18041b5a`, `0x180471bc`, finalization and component/partition metadata selection; establish bounds, integrity/authenticity policy, write-error propagation and power-loss behavior. No flashing is justified by this static analysis.
5. **Complete application semantics:** recover all command bodies and numerical call graphs with correct RISC-V ABI/FP signatures; labels and a full dispatch table are not complete reverse engineering. No original source or rebuildable module firmware has been recovered.
6. **Protocol behavior:** the frame/parser instructions are real, but stream fragmentation, bounds, timing, device acceptance and concurrency have not been exercised. No generated frame was sent.

Only this report and the dedicated E directory were created/modified for this task. Shared `INDEX.md`/completion ledger were deliberately untouched. There was no Git commit or push.
