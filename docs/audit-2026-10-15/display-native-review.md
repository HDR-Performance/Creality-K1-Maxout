# display-server: offline touchscreen semantic audit

## Result and limits

The PDR-guided export exposes actual LVGL event registrations, numeric command switches, protobuf-c construction and SysV sends, plus shared-memory/status-to-widget paths. Selected print, temperature, PID, leveling and update gates are recovered below. **This is a bounded static semantic review, not complete UI recovery, a working protocol implementation, observed printer behavior, or a physical-safety assessment.**

Only saved local code exports and selected ELF metadata were inspected. No SSH, API/network/serial request, printer helper, target execution, hardware access, private-key read, or stored device identity/calibration/configuration read occurred. References to code that reads files or controls heating describe the binary; this audit did not execute those calls. Large resource payloads were not inspected. Parent owns REA and function-boundary repairs; this review neither used nor changed that session.

### Evidence identities

Paths are relative to this report unless otherwise stated:

- **C** = `evidence/native-pdr/display-server-decompiled.c`; `C:Lx–Ly` are export line numbers, not embedded original-source log line numbers. Independently verified sanitized SHA-256: `8583201301530daf2b4ea6af79cb64ac512453ff896fe775beb8efca69ba6672`. Parent redaction provenance: `evidence/parent-verification/credential-redaction.json`. No credential value is reproduced here.
- **T** = `evidence/native-pdr/display-server-functions.tsv`. Independently parsed: 4,246 rows, 4,242 `true` and four `false`: `00494cc8`, `004b3aa0`, `004bb0f8`, `00517d18`.
- **B** = repository-root `dumps/active-1.3.3.46/rootfs/usr/bin/display-server`; independently hashed 18,465,740 bytes, SHA-256 `05c5053775012e1af34166d897c9493898c553531d40a1b369edf30b226a703a`.
- **M** = `master-server-review.md`, a separate earlier-export review. Its master-side origin and IPC semantics are corroborating boundary evidence, not proof that every display request has been followed through master.

Parent-supplied recovery boundary: 3,864 validated PDR entries and six unresolved exact-entry overlaps at `00420fc0`, `0054c9e4`, `0056b210`, `0056bb70`, `0056bba0`, `0056bbd0`. Supplementary `evidence/display-retry/display-retry.tsv` independently confirms that `004b3aa0`, `004bb0f8` and `00517d18` now decompile; `00494cc8` still times out. Original T counts are historical and unchanged. The retry does not prove those recovered bodies semantically correct. A string-restricted read of `display-retry.c` adds AxisMove registrations in recovered `00517d18`, including `FUN_00513fd0` on event 4 (retry C:L6124) and `FUN_005175ac` on event 7 (L6055); remaining instruction-derived callback expressions and their complete downstream effects stay unresolved. No whole retry resource/body dump was read. Parent reports overlap-neighborhood assembly captured without destructive function splits; exact-entry ownership remains open. Successful decompilation is not semantic validation: C contains 1,512 warning comments, including unreachable blocks and unrecovered indirect branches. In particular, exported set-command bodies at `0047c0b8`, `0047f038` and `004e4474` substantially repeat the same logic; tiny adjacent entry points and missing call arguments expose boundary/prototype uncertainty. Treat these as related recovered regions, not three independently verified implementations. Instructions/ABI reconciliation remains open.

## 1. Touch events reach real callbacks

`0040dfe4` is identifiable as LVGL `lv_obj_add_event_cb` from its diagnostic and descriptor writes: it appends a 12-byte event descriptor containing callback, user data and filter (C:L9085–L9113). `0040df40` extracts the event code with `event+8 & 0xffffff7f` (C:L9005–L9011). Selected callbacks test numeric event `7` (consistent with LVGL clicked); this report retains the number rather than assuming every touchscreen action is a click.

Concrete registrations, not nearby text guesses:

| UI object / registration | Callback and recovered behavior |
|---|---|
| Preview `DAT_020068ac`, C:L130842 | `pdr_4eadcc`; event `7`, print-state gate, optional material-sensor confirmation, selected-file command construction. |
| Printing `DAT_0200d258`, C:L146127 | `0050e138`; event `7`, chooses pause/resume callback according to `DAT_01589354`, passes callbacks to `00555e7c`. |
| Printing temperature objects, C:L146123–L146130 | `0050e004/0050e0a4` open hotend numeric entry; `0050df10/0050e054` open bed numeric entry. |
| Update `DAT_0158e7c8`, C:L175775 | `005594c8`; event `7`, print-state rejection before update request. |

The generic two-button dialog `0053d9ac` registers both buttons to `00538ef4` with user data and stores the supplied callback pair in `DAT_021764b4/b8` (C:L164242–L164243, L164334–L164338). `00538ef4` checks event `7`, selects the first callback for user data `'1'` or the second for `'2'`, checks non-null, then invokes it (C:L162022–L162043). Ghidra labels this indirect call an unrecovered jump table; the construction/selection makes these selected targets traceable, but not every dialog owner or callback lifetime/thread behavior.

## 2. Command namespaces and UI-to-master boundary

Do not confuse UI flags with transmitted command IDs. `0047f048(flag,data,len,is_set)` logs the tuple; a nonzero `is_set` calls the recovered set region `004e4474`, otherwise it calls `004e11e0(flag,len,data)` (C:L94756–L94779). The set call is printed without its arguments despite the callee's three-argument signature. The logical route is evident, but the literal pseudocode is not compilable ABI documentation.

The set region switches on `(flag-1)&0xff` (C:L127499). It builds `DisControlPrint`, packs via `00569c80`, and emits:

```text
+0x00  mtype = 1
+0x04  origin = 0x38
+0x08  command = 0x150
+0x0c  declared protobuf payload length
+0x10  protobuf bytes
```

Construction and send: C:L129710–L129723. `004dc0f4` passes the supplied length directly to `msgsnd(DAT_015892d4,...,0x800)` (C:L123469–L123510). Initializer `pdr_4dfd28` obtains outbound queue key `0x10540ee` and inbound key `0x1054114`, each flags `0x3b6`, drains inbound, issues startup queries, then repeatedly calls the receive dispatcher (C:L125058–L125095). These are binary constants, not observed live queues. M's master origin `0x12` is a different routing layer; it must not replace display's explicit `0x38` origin.

### Selected command-to-payload map

Descriptor names/fields below were read directly from B using ELF PT_LOAD VA-to-file mapping, 32-bit protobuf-c descriptor layout, and 48-byte field records. They are code-selected structures, not a scan of resource blobs. Member offsets are native ABI offsets, **not** protobuf wire offsets. Type 15 is bytes, not string; tag numbers below are wire tags.

`B:VA 01573f44` = `DisControlPrint`, native size 532, 61 fields. Selected fields: `print` tag 6/member `+0x34`; `printCtr` tag 7/`+0x3c`; `nozzleTemp` tag 2/`+0x14`; `bedTemp` tag 3/`+0x18`; `autoLevel` tag 22/`+0xe0`; `tempPidPre` tag 82/`+0x1b4`; `startAutoPid` tag 83/`+0x1bc`; `startUpgrade` tag 52/`+0x198`; `cancelUpgrade` tag 53/`+0x19c`; `laserCalibration` tag 110/`+0x210`.

| UI flag | Recovered set operation | Evidence |
|---|---|---|
| `1` | Parses file selection and calibration flag into nested `print` (`MutableTypeData`). One selected-file path calls `004d65dc` to resolve the ID and sets bytes path and integer calibration fields. | C:L127500–L128065, especially L127967–L128035; B:VA `01573208`, fields `int_v` tag 2 and `bytes_v` tag 4. |
| `3` | Prefix `'1'` selects `bedTemp`; model `0x3ea` selects bed member `heater_bed_0`, otherwise `heater_bed`. Prefix `'2'` selects `nozzleTemp.extruder`; remaining text goes through `atoi`. | C:L128083–L128122; B:VA `01576054` HeaterBed, `01576170` Extruder. This exact descriptor mapping is stronger evidence than misleading local labels. |
| `9` | Leveling switch: manual XY positions, auto-level integer `DAT_02004cc4`, point-selection bytes and probe-setting bytes. | C:L128655–L128763. |
| `0x0d` | PID preferences: prefix `'1'/'2'` selects id 1 temperature/time, `'3'/'4'` id 2; numeric suffix parsed by `atof` and truncated to integer. `'5'` sets startAutoPid 1; `'7'` sets it 2. | C:L128964–L129026; B:VA `015774b0` TempAutoPidPrefer: id tag 1, temp tag 3, time tag 4. |
| `0x0f` | Prefix `'1'` through `'5'` maps to `printCtr` values 1 through 5. | C:L129083–L129123. |
| `0x1a` | Selects upgrade slot by prefix `'1'..'4'`, using previously cached metadata, then attaches `startUpgrade`. | C:L129228–L129280. |

`UpgradeInfoList` B:VA `01573934`: members `+0xc/+0x10/+0x14/+0x18` are linuxOTA/linuxLocal/mcu1OTA/mcu1Local respectively; tags 1–4. Thus the four prefix choices map to those exact slots. `UpgradeInfo` B:VA `01573b20` includes version/name/url/progress/state, with progress tag 7/native `+0x50` and state tag 9/native `+0x64`. No cached URL or device value was read.

**Master-side completion remains partial.** Display sends protobuf `0x150`; M establishes the master Display-manager/Controller routing and Klippy-side control behavior, but its `0x1776/0x1778` internal commands are not automatically synonymous with `printCtr` 2/3. This audit does not claim a complete `0x150 → master conversion → Klippy → MCU` trace.

## 3. Print confirmation and state gates

### Starting a selected file

Preview callback `pdr_4eadcc` rejects unless event is `7` and `DAT_01588c14 == 1`; rejection shows a toast. If material sensor state `DAT_0158db9c == '4'`, it constructs a two-button dialog with continue callback `004eacd8` and alternate callback `004eac40` (C:L130337–L130399). Continue dismisses the dialog and proceeds with the selected ID/location/calibration toggle (C:L130297–L130332). This is an explicit override path, not a non-overridable material interlock. The direct path also rejects a nonpositive selected ID (C:L130401–L130409); that particular check is not repeated in the continue callback.

`0047f4d4` turns location 1/2 into `11\t<ID>\t<0|1>` and location 3 into `21\t<ID>\t<0|1>`, then calls flag 1/set (C:L95024–L95049). `0047fdfc` separately formats `12\t<ID>` for nonzero ID (C:L95716–L95740); its complete downstream meaning is not assigned here. These are actual format strings, not filenames inferred from UI resources.

### Pause, resume, stop and power-loss choices

Printing callback `0050e138` branches on `DAT_01589354`: value 3 chooses `pdr_50e340`, value 2 chooses `pdr_50e288`; special states 10–13 show messages instead. It supplies those and `0050dbd8` to `00555e7c` (C:L145280–L145334). The full custom confirmation widget is not recovered in this review; do not infer button text/order from callback argument order alone.

- `0050dbd8 → 0047f5b8` emits flag `0x0f`, prefix `'1'`, i.e. `printCtr=1` (C:L144968–L144978, L95068–L95077).
- `pdr_50e340` refuses when `DAT_01f8f7b5 != 0`; otherwise emits prefix `'2'`/`printCtr=2` (C:L145375–L145394).
- `pdr_50e288` redirects when material sensor is `'4'` and no override flag; it also refuses while `00517540()` is nonzero. Only its remaining branch calls `0047f5e8`, prefix `'3'`/`printCtr=3` (C:L145339–L145370, L95082–L95091). Function naming as resume is an inference from the paused-state UI context, not a wire enum recovered from master.
- Power-loss prompt `005116b4` installs callbacks `pdr_50ddb4` and `pdr_50dda8`, guarded by a prompt-present flag. Those clear that flag and emit control prefixes `'4'` and `'5'` respectively (C:L146692–L146749; L145081–L145100; L95096–L95119). No recovery print or cancel command was executed.

These are client-side snapshots. No freshness, atomicity with master acceptance, universal enforcement, or safe response to stale/shared-memory state is established.

## 4. Thermal and calibration gates

Printing temperature callbacks open numeric-entry UI with commit callbacks `pdr_50db30/84`, which call `0047f150(value,0/1)`; the helper formats category prefix and integer then emits flag 3/set (C:L144924–L144967, L145148–L145255, L94784–L94805). Hotend entry maximum is 300, or `0x140` when `DAT_01f8f817` is nonzero; bed entry maximum is a snapshot-derived value minus `0xf` (C:L145148–L145203). These are UI entry bounds, not recovered independent heater limits. The common flag-3 parser merely applies `atoi`; no corresponding range clamp is visible in that selected branch.

PID screens have different gates:

- Hot PID start `00531078` requires event 7 and print state 1, sends formatted target preference followed by flag `0x0d` data `'5'`, sets an in-progress flag and disables a control (C:L158700–L158752). B confirms `005d7e48` contains only `'5'`.
- Bed PID start `005205cc` requires event 7, sends target preference then flag `0x0d` data `'7'`, sets its in-progress flag and disables a control. Its inspected body has **no equivalent print-state test** (C:L150944–L150975). B confirms `00570578` is `'7'`. This is a bounded difference between two handlers, not proof that bed PID is reachable while printing or lacks all upstream/downstream guards.
- Up/down controls use pre-increment/decrement thresholds, not universal clamps: hot up checks `<0x123`, hot down rejects `<0xbe`; bed up checks `<0x6f`, bed down rejects `<0x1e` (C:L158221–L158319, L150499–L150636). Do not label those threshold constants as final safe operating ranges.
- Bed-mesh callback `005016e0` accepts event 4, sends flag 9 data `'21'`, disables controls and updates a 49-entry widget grid (C:L140022–L140057). B:VA `005d5c68` confirms `'21'`; the set switch maps prefix 2 to `autoLevel=DAT_02004cc4` (C:L128699–L128702). There is no separate confirmation dialog or print-state guard in this inspected handler; full caller gating and calibration execution remain untraced.

Temperature renderers `00510b80/00510c7c` update current/target labels, then use an unsigned difference predicate and repeated-update counter to change display controls (C:L146220–L146299). These are presentation-state transitions, not proof that temperature has physically stabilized or that heating is shut down on failure.

## 5. Update gates and presentation

Registered update callback `005594c8` checks event 7, rejects unless print state 1, compares displayed versions against base string `1.3.2.20`, and has an additional language-index-10 downgrade branch. Depending on the currently displayed action label, it invokes flag `0x1a`/set with code-selected one-byte literals, then changes button/progress visibility (C:L175348–L175489). The branch on a localized current label is part of recovered behavior; it is not package authenticity verification. No second confirmation callback is installed in that selected body. Its exact translated button wording was deliberately not reconstructed from bulk resources.

`0055aad0(mode)` accepts only modes 1–4 and calls GetPrinter flag `0x1a` with corresponding digit (C:L175784–L175823). The get-command switch packs an upgrade-info query and transmits command `0x14a` (C:L83444–L83511). The receive dispatcher routes `0x14b` to `004d4110` (C:L124316–L124318); complete metadata/error handling there remains outside this trace.

GetPrinter response case `0x1a` separates a status character/progress text and routes K1-family models to `0055abe8` (C:L85937–L85957). The renderer uses digit states 0–8 to select labels/visibility and passes `atoi(progress)` to a bar setter (C:L175827–L175906). This demonstrates progress presentation, not successful download, authenticated firmware, completed partition writes, durable commit, reboot success, or rollback safety.

## 6. Master-to-UI status and acknowledgments

`004dd38c` blocks in `msgrcv(inbound,buffer,0x2010,0,0)` then switches on envelope command (C:L124008–L124065). Selected routes:

| Inbound command | Handler / consequence |
|---|---|
| `0x12f` | Reads `/device_state_shm` through semaphore/shared-memory helper, compares cached configuration snapshot fields, updates selected UI outputs (C:L124748–L124840). |
| `0x133` | `004dc438`: reads a `0x46e4` shared snapshot; updates cached status, temperature every pass, print-state on change and selected differences (C:L123644–L123690, L123764–L123805; L125022–L125024). |
| `0x137` | `004d2b24` selected file/detail path, not a temperature-ready acknowledgment (C:L125018–L125020). |
| `0x151` | `004d5fe4` unpacks the control result and emits operation-specific SetPrinter responses (C:L124143–L124145; L120416–L120618). |
| `0x153` | Unpacks upgrade state/progress and emits local response flag `0x0c/0x0d/0x0e`, conditional on slot/presence fields (C:L124431–L124471). |

`004d7948` formats five temperature-related snapshot integers and calls `004d1a50(3,...)`; `004d1a50` invokes `00476388` (GetPrinter response) (C:L121384–L121409, L118618–L118647). `004d6e08` maps raw master print state to a local text code and responds on flag `0x0f`; examples are raw 2→`02`, 1→`03`, 3→`00`, default→`01` (C:L120843–L120895). GetPrinter response case `0x0f` parses the suffix into `DAT_01588c14` (C:L85320–L85342). Therefore the UI's state 1 gate is a translated/cached state, not the raw master enum.

Control result `004d5fe4` selectively produces responses for homing, movement, leveling, console, Wi-Fi, upload and laser calibration. Laser calibration produces `a1` only when both result-present and result are nonzero, otherwise `a2`, on local flag `0x1b` (C:L120475–L120498, L120573–L120579). SetPrinter response `004d265c` calls `0047c0c0`; its flag `0x1b`/prefix `'a'` branch calls `0050dae8` only for model `0x3ec` (C:L118936–L118965; L90527–L90543). This proves a selected result-to-UI path, not the laser's calibration algorithm, beam safety, or measurement validity.

A generic successful result falls back to the **single last-command cache** (`DAT_01f94aec`, `DAT_01f94ae8`, `DAT_01f94a20`), populated by the set dispatcher (C:L127421–L127440, L120500–L120503). This raises an offline correlation question when multiple commands overlap; no per-request identifier or proven serialization was recovered on this path. Do not claim an acknowledgment guarantees the user's particular most recent action succeeded.

## 7. Review leads and unresolved work

1. **Envelope/copy validation:** send producers bound the copy to `0x2000` while retaining original declared length/send length (C:L129710–L129722). SysV msgsz excludes mtype, whereas the recovered send convention uses payload+`0x10`. Receivers consume declared payload length after only a positive receive test. Confirm exact machine instructions/all producer-consumer contracts before calling this exploitable.
2. **Local parser bounds:** set dispatcher first makes a bounded cache copy but then `memcpy`s caller length into a zeroed 100-byte local (C:L127421–L127440). Selected formatted copies and token parsers need instruction-level capacity/null checks. No malformed input was generated or submitted.
3. **Entry/prototype repair:** related `+8` callback entries (`00476388`, `0047c0c0`) and repeated set bodies require parent-owned instruction/boundary reconciliation. Missing arguments in C are unknowns, not evidence arguments are actually omitted at runtime.
4. **Coverage:** one still-failed function (`00494cc8`), six exact-entry overlaps, three supplementary recovered bodies with only selected retry registrations inspected, untraced callbacks/custom widgets, remaining command cases, touchscreen input acquisition, locks/event-loop thread ownership, master conversion and MCU/thermal enforcement stay unresolved. Retry evidence supersedes three historical decompilation failures, not their outstanding semantic coverage.
5. **Physical safety:** UI confirmation/state checks are neither hardware interlocks nor evidence of heater runaway protection, cold-extrusion protection, motion clearance, laser interlocks, authenticated update/recovery, or safe interrupted-calibration behavior. No hardware safety or recovery test was authorized/performed.

Machine-readable questions, evidence anchors and acceptance conditions are in `display-native-gaps.json`. No original evidence, master report or other audit file was modified by this worker.
