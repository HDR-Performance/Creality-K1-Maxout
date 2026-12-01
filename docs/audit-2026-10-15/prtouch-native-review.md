# Native pressure-probe/Cython boundary review — 2026-10-15

## Outcome and boundary

**Recovered executable binding records and module-registration code, not merely printable method names.** Both native wrappers in the immutable 1.3.3.46 root are byte-identical to the corresponding binaries in the locally available public 1.3.3.5 tree. Selected host-side sample assembly, trigger-coordinate arithmetic and shutdown-aware waiting are statically traced. Full probe, self-check, retry and mechanical-abort behavior remains incomplete; this is not a replacement-readiness or safety certification.

No printer contact occurred: no SSH, API, serial, hardware command, target execution or vendor-module import. No calibration, identity/private configuration, or saved p2/p9 dumps were read. Shared REA state was not used or changed. All analysis was of local immutable code bytes. Existing source and reports were read only; outputs are these two new reports and `evidence/native-prtouch/`.

Evidence abbreviations:

- **R**: `dumps/active-1.3.3.46/rootfs` under this repository.
- **K**: `R/usr/share/klipper`.
- **P**: sibling `../work/K1_Series_Klipper-1.3.3.5`.
- **E**: `docs/audit-2026-10-15/evidence/native-prtouch`.
- **ELF VA** means the unrelocated ELF address; **GVA** means the address in the Ghidra export. **GVA = ELF VA + 0x10000** in these imports. File offsets are labeled separately. None is a live process address.

## 1. Identity and provenance

| Artifact under K/klippy/extras | Bytes | SHA-256 |
|---|---:|---|
| `prtouch_v1_wrapper.cpython-38-mipsel-linux-gnu.so` | 1207016 | `ac2b3bf16d9005462eaa69d6fe73c27fde0ebdd0d0afed1aa690691debc058d7` |
| `prtouch_v2_wrapper.cpython-38-mipsel-linux-gnu.so` | 1175124 | `2cbcbfed9b7e3d95a7b4956b5c94c3dc1fad59dcdb83381ddd1fc9283c0a16a6` |
| `prtouch_v2.py` | 1336 | `99bde96b9c72b564ee259e07d94c24e781409de9eaa7d5d887d7becb6ac12d07` |

Both libraries are ELF32 little-endian MIPS (`e_machine=8`) and carry CPython-3.8-specific imports. Public-tree wrapper binaries hash identically to R; exact paths and comparisons are retained in `E/verification.json`. This is binary correspondence, **not** a reconstruction from publicly available wrapper implementation source. The filename search in P found wrapper `.so` files and `prtouch_v2.py`, not matching wrapper `.py` implementation files. Embedded traceback paths `klippy/extras/prtouch_v1_wrapper.py` / `prtouch_v2_wrapper.py` are build-time source identities, not recovered source files or verified source commits.

Prior acquisition/hash-binding claims remain owned by the existing audit; this pass independently hashed the local artifacts and did not recontact the device. Local hash identity does not establish the current active configuration, which native version is selected on hardware, or which MCU firmware is running.

## 2. Source/native selection and registration

`K/klippy/extras/prtouch_v2.py:6-17` imports both wrappers. `load_config` reads `pr_version` with default 1 and bounds 0..100, selects `PRTouchEndstopWrapper(config)` for exactly 1 or 2, then registers `probe.PrinterProbe(config, vrt)`. Other accepted integers leave `vrt` unassigned in this source; this audit did not test that branch. Do not substitute readable legacy `prtouch.py` for this native path.

The native initialization chain is recovered as follows:

| Stage | v1 | v2 |
|---|---|---|
| Exported initializer, ELF VA / GVA | `0x12e94` / `0x22e94` | `0x12e40` / `0x22e40` |
| `PyModuleDef` ELF VA | `0x13487c` | `0x12ca00` |
| Module slots ELF VA | `0x1348b0` | `0x12ca34` |
| Slot 1 / create function ELF VA | `1 / 0x6b0c` | `1 / 0x6cc0` |
| Slot 2 / module-exec ELF VA | `2 / 0x7560` | `2 / 0x7520` |
| Cython function-object factory GVA | `0x1744c` | `0x27158` |

`PyInit_*` calls imported `PyModuleDef_Init`; the raw module structs and terminated slot pairs are parsed in `E/registration-proof.json`. Module-exec bodies were independently decompiled at GVA `0x17560` and `0x17520`. v2's exec function was initially missed by function discovery and was explicitly created from the parsed slot address **before** analysis in the final initialization pass.

The factory bodies allocate GC-managed objects via `_PyObject_GC_New`, store the supplied method-definition pointer at object offset `+8`, initialize fields and call `PyObject_GC_Track`. The exec bodies pass individual method-definition pointers to that factory and insert returned objects into a dictionary via `_PyDict_SetItem_KnownHash` or the generic object-setitem fallback. The proof script resolves **71 distinct method records in 71 factory call sites for each module**; this is code-to-record evidence of registration.

The raw 16-byte `PyMethodDef`-layout records contain name pointer, executable function pointer, flags and doc pointer. Contiguous ranges, inclusive of the final record start:

- v1: file offsets `0x1248c8..0x124d28`: **71 records**.
- v2: file offsets `0x11cb1c..0x11cf9c`: **73 records**, including two nested helper definitions, `_correct_check` and `_correct_bed_mesh_one_data`, not created by module exec's top-level 71 call sites.
- Each library also has a separate `__reduce__` definition. It is not counted as a pressure-wrapper class method.

These are individual Cython function definitions used to populate a Python class dictionary, **not a conventional NULL-terminated `tp_methods` array**. Calling flags include `0x3` (`METH_VARARGS|METH_KEYWORDS`), `0x8` (`METH_O`) and, for a nested helper, `0x4` (`METH_NOARGS`). Flags describe the C calling convention, not a full Python signature or safe-to-call status. No registrations were invoked.

Full record inventories: `E/v1-elf.json`, `E/v2-elf.json`; registration call-site lines and exact record matches: `E/registration-proof.json`. v2 adds `correct_bed_mesh_data` and its two nested helpers; v1 alone has `clear_nozzle_quick`. No claim of semantic equivalence follows from the many shared names.

## 3. Exact function evidence and selected control behavior

The following addresses are **GVA**, with the translation to ELF VA stated above. Raw pseudocode is in `v*-corrected-decompiled.c`; selected larger bodies are in `v*-focused.c`. `v*-annotated.c` combines these and substitutes decoded Cython string-object slots as `CYSTR("...")`. Those annotations are reversible evidence aids, not compilable original source. `v*-cython-strings.json` retains each record's raw file offset, string address and destination object slot; `v*-selected-index.json` gives annotated-file line anchors.

### 3.1 Probe facade is not the sensing algorithm

| Entry | v1 GVA | v2 GVA | Observed behavior on its normal positional path |
|---|---|---|---|
| `query_endstop` | `0x279b8` | `0x27d54` | Validates arguments, returns Python False. |
| `home_start` | `0x27ba0` | `0x27f3c` | Accepted positional counts 5..6 return Python True; keyword paths include unresolved switches. |
| `home_wait` | `0x8d07c` | `0x79234` | Validates two explicit positional arguments, returns Python True. |
| `probe_prepare` | `0x8ccac` | `0x7904c` | Normal positional path returns None. |
| `probe_finish` | `0x8ce94` | `0x7941c` | Normal positional path returns None. |
| `multi_probe_begin` / `end` | `0x26eac` / `0x26ecc` | `0x27118` / `0x27138` | Trivial None-return bodies. |

These actual return paths are important: a method named `query_endstop` here does **not** prove a physical input is sampled, and `probe_finish` is not demonstrated to issue an unconditional stop. The ordinary `PrinterProbe` source calls the facade (`probe.py:79-104,126`), but physical pressure-probe control also uses the native wrapper's separate command/sampling machinery. Generic facade behavior must not be read as a complete physical-abort implementation.

### 3.2 Sampling crosses an asynchronous command/result boundary

Concrete handlers and assembly helpers:

| Function | v1 GVA | v2 GVA |
|---|---|---|
| `_handle_result_read_pres_prtouch` | `0x70600` | `0x5de38` |
| `_handle_result_run_pres_prtouch` | `0x7088c` | `0x5e0c4` |
| `_handle_result_run_step_prtouch` | `0x717a8` | `0x11dcd8` |
| `ck_and_manual_get_pres` | `0x57668` | `0x46cbc` |
| `ck_and_manual_get_step` | `0x59d98` | `0x493ec` |
| `_build_pres_config` | `0x73140` | `0x5f35c` |
| `_build_step_config` | `0x75b6c` | `0x61d88` |

The pressure-run handler reads result keys `tri_time`, `tri_chs` and `buf_cnt`, transfers them to `pres_tri_time`, `pres_tri_chs`, `pres_buf_cnt`, and assembles records with `tick` and `ch0..ch3` values. The step handler reads `tri_time`, builds records with `tick`, `step` and `index`, and updates step-result state. This is visible dictionary access/set and loop logic, not only a string match. v2's step handler also branches through `safe_move_z_tri_call_back`, `run_sta_status` and `safe_move_z_all_cnt`; callback completion and physical stopping guarantees have not been established.

The manual-get helpers inspect result counts against `MAX_BUF_LEN`, use indexed retrieval through `manual_get_pres_cmd.send` / `manual_get_steps_cmd.send`, and reconstruct result records using the same time/channel/index fields. v1 pressure assembly exposes `insert`; step assembly does so in both versions. This establishes a host-side missing/partial-result recovery layer. It does **not** establish out-of-order robustness, duplicate suppression, bounded communication loss, ADC scaling, sampling jitter limits, overflow handling or a universal timeout. Those require full branch/data-flow review and MCU implementation evidence.

Native `_build_pres_config` actually calls `pres_mcu.add_config_cmd` and accesses `pres_oid`, `use_adc`, `pres_cnt`, pin parsing and swap-pin fields. That is stronger than a declared MCU schema but still only host-side configuration construction. No private selected pin values were read.

### 3.3 Trigger-coordinate/filter processing is real native code, partly recovered

`cal_tri_data` binds at v1 GVA `0x127338` and v2 `0x84b80`; the accepted no-keyword path passes five required plus one optional explicit argument to implementation **v1 `0x11be80` / v2 `0x796c8`**. Embedded traceback identities inside these bodies corroborate `PRTouchEndstopWrapper.cal_tri_data` and the respective wrapper source path. Both implementation bodies decompiled successfully in the 48-second focused pass; each has a 46264-byte Ghidra body. This is not proof they are byte-identical or fully semantically equivalent.

Selected operations in v2 `0x796c8` (also inspect `E/v2-instructions.tsv` for native instruction evidence):

- It obtains valid channels via `get_valid_ch`, works with pressure/step sample sequences and `step_tri_time`, and branches on `use_adc` (error/source marker around `0x5b0f..0x5b11`, embedded source line `0x2d1`). Consequently ADC/non-ADC behavior must not be collapsed into one assumed formula.
- Its arithmetic uses Python numeric APIs plus `math.pow`, `sqrt`, `fabs`, `pi`, `atan`, `sin` and `cos`. The `atan` path explicitly subtracts sequence endpoint values and divides by a sequence-length-derived quantity before trigonometric processing. Exact indices and all geometric conventions have not been fully normalized.
- At markers `0x5c94..0x5caf` (embedded source lines `0x2e6..0x2e7`), it reads `cal_hftr_cut` and `tri_acq_ms`, performs true divisions, forms a sum and divides one intermediate by that sum. The retained operation chain is `R = intermediate / cal_hftr_cut; D = another_intermediate / (constant / tri_acq_ms); coefficient = R / (R + D)`. This is **consistent with** a first-order high-pass coefficient construction, but the constants, recurrence, initialization and full frequency response are not certified here. The high-pass interpretation is inference; the divisions and field accesses are observed code. No claim is made that names `tri_hftr_cut`/`tri_lftr_k1` alone recover either filter.
- At markers `0x6082..0x6094` (embedded source lines `0x309..0x30a`), it multiplies a computed step-domain quantity by `self.mm_per_step`, then computes `param_3 - converted_quantity + param_6`. It formats the associated `start_pres/tri_pres/end_pres`, `start_step/tri_step/end_step`, `mm_pre_step/out_mm/start_pos_z/cal_tri_z/oft_z` diagnostic records and updates trigger-info state. This demonstrates sample-to-distance/coordinate computation, but the scalar's full derivation, interpolation edge cases, units, direction and correction semantics still need closure.

The focused second pass also recovers **bed_mesh_post_proc** implementations v1 `0x9ff2c` / v2 `0xf954c`, corroborated by their traceback identities. Do not mislabel them as `run_step_prtouch` merely because they follow its binding in address order. v2 accesses `correct_tri_hold`, invokes `correct_bed_mesh_data` on a branch, and calls `run_step_prtouch`; the correction algorithm is not comprehensively audited here.

### 3.4 Shutdown/error paths: two concrete observations, not a safety proof

**Shutdown-aware waiting:** `delay_s`, v1 `0x67e60` / v2 `0x55698`, obtains the printer reactor and `monotonic()`, calls `printer.is_shutdown()`, and on a true result returns None before the subsequent `toolhead.get_last_move_time()` / `reactor.pause(now + delay_s)` path. In v2 the shutdown true branch goes to `LAB_00055c70`; the normal pause path reaches `LAB_00055c84` on completion. That proves a host wait shortcut, not that pending hardware motion is cancelled, heaters are disabled, or every native loop checks shutdown.

**Error handling is not simply motor disable:** `ck_and_raise_error`, v1 `0x68fbc` / v2 `0x567f4`, tests its condition argument and returns None immediately if false. On the observed true positional path it logs, calls `enable_steps`, computes step counts, resets `step_res`, and constructs a `start_step_prtouch_cmd.send` call; a later loop compares received step-result count against `MAX_BUF_LEN` and uses the delay helper. Therefore its name must not be treated as an unconditional immediate stop. The complete condition-to-retraction/exception/shutdown chain, retry ceilings, communication deadlines, and behavior if a callback never arrives remain unresolved.

Native strings advertise named errors for read-data timeout, constant pressure, noise, unsensed channel, lost result data, swap-pin detection, missing trigger, lost steps and G28 probe retry exhaustion. **Strings are not proof of an enforced guard or its threshold.** The large self-check implementation regions v1 `0xf5468` / v2 `0x84f70` still timed out at 48 seconds; their retained instruction exports do not by themselves close these policies. No claims about exact safety thresholds are made from diagnostic wording such as “11ms”.

## 4. MCU/source boundary that remains closed

`P/src/prtouch_v2_compile.c` provides command declarations and response-format scaffolding, not the proprietary command-handler implementation. It must not be used to claim that pressure acquisition, filtering, trigger timing, step cutoff or abort handling on the MCU has been reconstructed. P also contains architecture-specific `prtouch_v2_cm*.o` files; they were only filename-inventoried here, not analyzed or executed. Neither packaged MCU command dictionaries nor host wrapper decompilation proves those object files match a running controller or implement a safe stop.

## 5. Reproduction, tool limits and evidence quality

Analysis used installed **Ghidra 12.1.4 PUBLIC**, language `MIPS:LE:32:default`, and the supplied JDK at `C:/Users/db524/VCM-ReverseEngineering/tools/jdk21/jdk-21.0.12.1+1`. Only the analysis engine ran. Each headless process used a fresh owned scratch project, `-max-cpu 2`, `-analysisTimeoutPerFile 240`, an outer 420-second subprocess timeout, and `-deleteProject`; no empty batch arguments were passed. No libraries were dynamically loaded from the firmware.

Run from any local working directory using absolute paths to E:

1. `python <E>/inspect_prtouch.py` — hashes and parses ELF sections, symbols, strings and definition records with stdlib only.
2. `python <E>/run_corrected.py 1`, then `... 2` — broad bounded exports. Method addresses are adjusted by `currentProgram.getImageBase()`. `PrtouchPrepare.java` disables expensive switch recovery. The current script also seeds v2 module exec from its proven slot address.
3. `python <E>/run_focused.py 1`, then `... 2` — 48-second/function selected exports and native instructions.
4. `python <E>/run_init.py 1`, then `... 2` — explicit module-exec evidence. `run_init.py` derives a runner from the retained, readable `run_focused.py`; it executes only this analysis runner, never a vendor module.
5. `python <E>/annotate_prtouch.py`; `python <E>/map_correspondence.py`; `python <E>/verify_registration.py`; `python <E>/verify_prtouch.py`.

The first exploratory `run_ghidra.py` pass failed to account for Ghidra's shared-ELF image base when assigning method labels. **Do not use its `v1-decompiled.c` / `v2-decompiled.c`, unqualified function/dataref outputs, or binding labels as semantic evidence.** These are retained only as failed-attempt history; authoritative exports contain `corrected`, `focused` or `init` in their names. That initial v1 analysis hit the 240-second analysis budget; the tool wrapper timed out while the sequential runner continued locally. Subsequent corrected runs disabled switch analysis and completed analysis in approximately 33/32 seconds. All final init runs exited 0. No target execution substituted for failed decompilation.

Corrected broad-pass inventory: v1 **168 functions, 158 successful/10 failed decompilations**; v2 **169, 161/8**. Focused passes recovered `cal_tri_data` and `bed_mesh_post_proc` in each, but not the large self-check body. Successful decompilation does not mean correct or complete: logs retain MIPS p-code `<fsD>` warnings, keyword argument switch targets remain unresolved, indirect Python calls obscure data flow, and Ghidra function discovery is demonstrably incomplete. Later script improvements can change discovery counts on reproduction; original per-run counts/logs remain preserved. `E/verification.json` records current script hashes and raw comparisons, not an assertion that every exploratory run used the final script revision.

The companion `prtouch-native-gaps.json` separates binding recovery, partial host semantics, missing MCU algorithms, build provenance and hardware safety. No hardware/recovery tests were performed or authorized.
