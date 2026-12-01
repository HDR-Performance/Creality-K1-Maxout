# Update ABI follow-up — 2026-10-15

## Outcome and boundary

**UN04 is closed for static ABI/capture-bound recovery. UN05 is partially recovered, not closed:** download denominator, arithmetic operands, stale-progress delivery and abort convention are recovered; complete terminal ordering, callback lifetime safety and exceptional floating-point behavior remain unresolved. This is a new addendum, not an edit of historical gaps or exports.

Saved local ELFs only; no printer/network/SSH/API/serial contact, vendor execution, credential/identity/calibration copying or shared REA use. Four isolated Ghidra imports used `-noanalysis`, `-max-cpu 2`, analysis ceiling 240 seconds, process deadline 420 seconds, fresh projects and `-deleteProject`. All four exited 0 and emitted the exporter marker. No timeout reruns or function-overlap deletions were used.

Evidence below is relative to `evidence/update-abi/`: **UI**=`upgrade-server-instructions.txt`, **US**=`upgrade-server-supplement-instructions.txt`, **AI**=`app-server-instructions.txt`, **AS**=`app-server-supplement-instructions.txt`. Citations are instruction VAs, not original source lines. Raw bytes accompany each instruction. Source identities are in `run-manifest.json`; narrow ELF operands in `operand-decode.json`; `.pdr` records in each `*-pdr.json`; relocation-backed call names in `selected-symbols.json`. Final artifact hashes and validation are in `verification.json`.

## Linux worker 00402b10

### Exact pthread and command operands

Coordinator `00404104` saves incoming `a0` in `s0` at **00404120**. For the Linux branch it tests byte `[s0]` at **00404428**, then calls `pthread_create` at **00404500**, with:

- `a0`: address of its thread handle (completed in delay slot **00404504**).
- `a1`: zero, the default pthread attributes (**004044fc**).
- `a2`: **00402b10**, the worker start pointer (**004044e8,004044f8**).
- `a3`: **s0**, the exact incoming base/path pointer, not `s0+0x100` or a copied string (**004044f4**).

The worker's **00402b3c** delay slot saves incoming `a0` in `s1` before the logging call can clobber it. At **00402d0c** it calls getter `004094d8`; its returned pointer is `0x00430000-0x23c0 = 0x0042dc40` (UI **004094d8–004094e0**). The prior export's initializer binds this storage to `/etc/ota_bin/local_ota_update.sh`; this pass does not read referenced device files or execute that path.

At **00402d30** the recovered call is:

```c
snprintf(sp + 0x100428, 0x200, "%s '%s'", getter_004094d8(), incoming_path);
```

`a0` is the command buffer, `a1=0x200`, `a2=0x0040d3ec` (fixed-format bytes independently read), `a3` is the getter result (**00402d1c–00402d2c**); the fifth o32 argument is `s1` stored at caller `[sp+0x10]` in delay slot **00402d34**. Thus the omitted second `%s` is the pthread path. `snprintf`'s return is not checked; single quotes inside the supplied path are not escaped by this construction. These are static concerns, not a demonstrated exploit.

Both external call labels were independently checked: **00418510** and **00418710** are full 16-byte PLT/PIC thunks to `pthread_create` and `snprintf`; their GOT-PLT relocations are type 127. **+8** addresses (`00418518`, `00418718`) are their `jr t9` instructions, not evidence that the call starts at +8 or that the preceding setup should be deleted. GOT-PLT slots must be resolved through `.rel.plt`, not indexed relative to DT_PLTGOT's different GOT.

### Stack and stdout bounds

UI **00402b10–00402b34** subtracts `0x7ff0` and then `0x000f8650` from sp, totaling **0x100640 bytes**. The linked `.pdr` frame-size word independently equals **0x100640**.

| Buffer | Offset from fully adjusted sp | Capacity | Instruction evidence |
| --- | --- | --- | --- |
| Captured updater stdout | `+0x28` | `0x100000` bytes | zero at 00402dbc–00402dc8; capture at 00402dcc–00402de0 |
| Initial sync output | `+0x100028` | `0x400` bytes | 00402c38–00402c64 |
| Shell command | `+0x100428` | `0x200` bytes | 00402cf4–00402d34 |

Helper **00405c2c** saves the destination and capacity, opens the pipe, calls `fread(dst,1,capacity,pipe)` (**00405c5c–00405c6c**), discards the byte count, calls `pclose` (**00405c70**) and ignores its status. It then searches for the last newline and overwrites that newline with NUL if found (**00405c78–00405c90**). There is **no `dst[bytes_read]=0`, no one-byte capacity reservation, and no EOF/read-error check**. Pipe-open success yields 1 regardless of child status.

Because the worker prezeros the entire stdout region, a shorter read leaves an in-region NUL; a full `0x100000` read need not. A full read can make the helper's string search and the worker's `strlen`/`strtok` scan outside that buffer. Adjacent sync storage is not a guaranteed terminator or part of the stdout capacity. Removing a newline after an already-unbounded scan is not a termination guarantee. This confirms the prior safety concern while replacing the synthetic decompiler stack address with actual allocation and offsets.

## Progress/abort callback 00411594

### Boundary and why the old decompile stopped

Linked ELF32 little-endian `.pdr` has 32-byte records. App record **151**, file offset **877936**, starts at **00411594**, frame size **0x28**; its next record starts **0041166c**. The preceding function ends with `jr ra` at **0041158c**, delay-slot NOP at **00411590**. Callback prologue starts **00411594** and return/delay slot ends **00411668**. Neither entry nor entry+8 is a PIC preamble here. The selected worker likewise begins at `.pdr` record 11, file offset 103300, **00402b10**, and ends immediately before next entry **00403054**. No overlap repair is needed for either target.

Ghidra's default `MIPS:LE:32:default` disassembly still leaves four odd-FPR operations undecoded. Raw opcode fields nevertheless recover the sequence below. App `.MIPS.abiflags` separately reports ISA32r2, 32-bit GPRs, 64-bit CPR1 and FP ABI value **6** (FP64), consistent with independently addressable 64-bit odd FPRs. This is static ELF metadata, not observation of the printer's FPU mode.

### ABI, denominator and numerical expression

Registration is corroborated by AS **004123fc–00412424**: callback **00411594** is supplied as curl option **0x4e58** (`CURLOPT_PROGRESSFUNCTION`) and the downloader pointer as **0x2749** (`CURLOPT_PROGRESSDATA`); **00412428–00412438** sets NOPROGRESS to zero. The classic callback ABI is `int(void *clientp, double dltotal, double dlnow, double ultotal, double ulnow)`.

At entry, `a0` is saved at frame+0x28, `a2/a3` at frame+0x30/+0x34 (**004115a4–004115ac**). o32 double alignment skips `a1`; hence `dltotal` is the double reconstructed from `a2/a3`. `dlnow` is at incoming-sp+0x10, now frame+0x38. The arithmetic is:

| VA | Raw word | Recovered operation |
| --- | --- | --- |
| 004115b8 | d7c10038 | `ldc1 f1,0x38(s8)` — dlnow |
| 004115bc | d7c00030 | `ldc1 f0,0x30(s8)` — dltotal |
| 004115c0 | 46200843 | `div.d f1,f1,f0` |
| 004115c8 | d4409268 | load double **100.0** at 004a9268 |
| 004115cc | 46200842 | `mul.d f1,f1,f0` |
| 004115d4 | d4409270 | load double **0.5** at 004a9270 |
| 004115d8 | 46200800 | `add.d f0,f1,f0` |
| 004115dc–004115e4 | see AI | truncate to signed word, move to v0 and save |

For ordinary finite, representable values the candidate is therefore **`trunc_to_int((dlnow / dltotal) * 100.0 + 0.5)`**. The denominator is curl's **download total**, not API `firmwareSize`, bytes already downloaded, upload total or an object field. No denominator-zero check, finite-value check or upper clamp appears in this body. Exact NaN/infinity/out-of-range conversion result, floating exceptions and live FCSR are **not recovered/tested**; do not replace those edges with an invented percentage.

### Progress delivery and abort result

AI **004115e8–00411630** skips notification if the candidate is negative or equal to `[object+0x5c]`. Otherwise it calls **00413d28(object+0x40, OLD [object+0x5c])**, then stores the new candidate in `[object+0x5c]`. This is a **one-value-late delivery**, not a callback of the new percentage: **00411614–00411620** reloads and passes the old field, while the new value is stored only at **0041162c–00411630**. AS **00413d28–00413db4** corroborates the C++ callable wrapper/indirect invocation; its target is not resolved here. An empty callable can enter its throw path. Prior initializer pseudocode sets the field to zero, but no runtime callback sequence is claimed.

After that work, AI **00411634–00411650** reads the 32-bit run field `[object+0x58]`: **nonzero returns 0 (continue); zero returns 1 (abort)**. Cancellation independently clears that exact field at AS **004133dc**. The flag is tested after any progress notification, so clearing it does not by itself prevent one notification before the abort return. Curl's nonzero callback result requests abort; the prior transfer routine maps a nonzero curl result with cleared run flag to state 3. This is static call ordering, not a cancellation latency or lifetime-safety guarantee.

## Closure and remaining work

- **UN04: closed, bounded static recovery.** Exact pthread path, all command snprintf operands, stack allocation, stdout capacity and lack of guaranteed termination are supported by instructions and `.pdr`.
- **UN05: partial, not closed.** Denominator, ordinary numerical expression, stale-value notification and 0/1 abort convention are recovered. Its broader acceptance criterion also requires full terminal ordering and lifetime safety, which this focused pass does not establish.
- Unresolved separately: floating exceptional cases/live FCSR, concrete callback target and exception propagation, race/use-after-free protection across terminal callback deletion and global reuse, complete callback ordering, and all pre-existing broader authenticity/rollback/hardware gaps. No source-rebuild or device-execution claim.

## Provenance, issues and verification

Input SHA-256: upgrade-server `b78cb8796ffb5408906c821b5753349001033ee455ee58c2a70ec97ce2a57b15`; app-server `237369f4246b054f60023c186e6dea98ab0ce5bf2d238d40571ec874cb1ee230`. Script sources, bounded invocations and Ghidra stdout/stderr are retained. Generated instruction exports contain addresses/immediates rather than broad extracted strings; only two numerical literals and the command format were selected as code data. The original exports/binaries are unchanged.

The default-language odd-FPR limitation remains visible in AI, with raw decoding in a separate JSON rather than fabricated successful Ghidra output. A preliminary ordinary-GOT indexing hypothesis produced negative indices for PLT slots and was rejected; final symbol recovery uses exact `.rel.plt` entries. No result from that rejected hypothesis is used as evidence. Embedded path `CxyManager/CxyDownload.cpp` and prior log line numbers are source metadata only, not proof of a recovered vendor source tree. `update-abi-followup.json` keeps metadata, observations/inferences and unresolved items separate.
