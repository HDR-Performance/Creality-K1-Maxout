# Native updater review — 2026-10-15

## Result, scope and evidence identity

The recovered `upgrade-server` is principally an **IPC-to-shell/SWD executor**, not the firmware downloader or the main eligibility authority. Following its actual handoffs into the saved `master-server` and `app-server` exports recovers the surrounding policy and download path. Native Linux success is based on the stdout substring **`ota update ok`**, not the child exit status, partition readback, or a publisher-signature result. The earlier shell failure-propagation findings therefore survive and can reach native success reporting and reboot preparation.

Offline saved bytes only. No printer communication, network request, SSH, serial, live helper, vendor binary/script execution, private key/config/identity/calibration content inspection, or shared REA session change. Paths embedded in code are described without opening their referenced device files. Only this report and `upgrade-native-gaps.json` were created. No flash/recovery/thermal approval is implied.

Evidence aliases (all line numbers are **physical lines in these saved exports**, not original vendor source lines):

| Alias | Repository-relative file | Fresh SHA-256 |
| --- | --- | --- |
| U | `docs/audit-2026-10-15/evidence/native-pdr/upgrade-server-decompiled.c` | `aa45a5723369e115cc51500a649ebe8e047ba83b8fa74c8936074cb42f6f72ff` |
| M | `docs/audit-2026-10-15/evidence/native-pdr/master-server-decompiled.c` | `1fbdab389b94acdd26c45c6f9c5849b1b36f136857cd39488de22123f9c0522c` |
| A | `docs/audit-2026-10-15/evidence/native-pdr/app-server-decompiled.c` | `0002439d8ce37d2bdb11e71e077afaaaa8d1ec7e95caaa80ddadd9529a0d6571` |
| O | `dumps/active-1.3.3.46/rootfs/etc/ota_bin/` | individual shell references below |

Fresh hashes of the corresponding saved `dumps/active-1.3.3.46/rootfs/usr/bin/` ELFs matched `evidence/native-pdr/manifest.json`: upgrade-server `b78cb8796ffb5408906c821b5753349001033ee455ee58c2a70ec97ce2a57b15`; master-server `d5cc231a4cf945886fa95dd70c37e52c2414b637b27742732815c4f2604a8d66`; app-server `237369f4246b054f60023c186e6dea98ab0ce5bf2d238d40571ec874cb1ee230`.

Programmatic export-header counts: U **661**, M **1656**, A **3213**. The PDR manifest records U 459 validated entries, 368 newly created, 89 already defined, and two unresolved overlaps (`0040ce50`, `0040ce80`), no logged U analysis errors (`manifest.json:48–68`). This supersedes the earlier 101-function export's coverage limitation; it does **not** prove all executable/indirect behavior or argument recovery is complete. M and A retain their own manifest limitations. `pdr_*` names are analyst metadata-derived labels, not recovered source symbols. This report reuses exports; it does not claim new REA Evidence IDs or executed behavior.

## 1. Actual ownership and eligibility

### Native executor does not repeat a policy decision

`FUN_004034a4` / **004034a4**, U:814–910, accepts command **0x642**, unpacks an upgrade-info-list, clears a shared 0x400-byte buffer, and copies selected Linux/host/nozzle/bed file-path byte fields into successive 0x100-byte regions. The component pointer must exist and its path-presence field at +0x54 must be nonzero; data and length are +0x5c/+0x58. It then creates coordinator `pdr_404104` / **00404104** and frees the unpacked request. The log saying “check if an upgrade is required” is **not** a recovered version/model/signature check: these branches only check optional-field presence.

No length clamp to 0x100, explicit terminator insertion after each copy, origin authorization, print-state test, signature check, or executor busy guard appears in that handler (U:829–910). The cleared common buffer is shared with detached coordinators. Oversized fields and overlapping requests are consequently static memory/race hazards; exploitability and external reachability are not demonstrated.

### Master manager gates a normal start

`FUN_004732bc` / **004732bc**, M:53583–53624, accepts only when its in-progress byte `DAT_006d3820` is zero and the copied print-state member `local_b70` is zero; logs identify the alternatives as “device during upgrade” and “device printing.” This is not a heater, motion, voltage, watchdog or recovery-readiness check.

`FUN_00473f50` / **00473f50**, M:53972–53997, uses that gate, then calls `FUN_00473ebc` / **00473ebc**, M:53942–53968: set the busy byte, set device state to **5**, wrap supplied protobuf bytes as command **0x642**, origin **0x10**, send to upgrade-server. `FUN_00474018` / **00474018**, M:54389–54401, routes manager command **0x196e** through this gated path. Gate rejection only logs in the shown routine. Send failure is not propagated into clearing the busy byte here.

This partially closes earlier caller-serialization uncertainty, not all-entrypoint exclusivity: the executor independently accepts repeated 0x642 requests; its buffer is not transaction-owned; direct invocation of the shell entrypoint is outside the master gate. Component terminal responses also clear the manager busy byte individually (M:54766–54865), rather than proving an aggregate durable transaction.

### USB/local discovery allows some downgrades

`FUN_004734f0` / **004734f0**, M:53683–53938:

- Requires supplied software/hardware strings to be nonnull and at least two characters (M:53737–53747). `scandir` filters use **substring** `.img` or `.bin` and exclude a leading dot, not strict extension/type validation (`00473460`, M:53646–53660; `pdr_473418`, **00473418**, M:53628–53642).
- Selects filenames containing the supplied hardware string, extracts a version substring, and keeps the greatest candidate according to the native comparator (M:53761–53803). One delimiter is rendered as pointer arithmetic rather than a literal (M:53767,53776); its exact grammar is not established by this export.
- Accepts a candidate strictly newer than current, **or strictly older than current but at least the model-specific base**; equality is rejected (M:53884–53892). For model **0x3ec**, the base is `1.3.3.5` when the supplied fourth argument equals `"1"`, otherwise `1.3.1.19`; other branches are explicitly in M:53836–53873. This is not an unconditional anti-rollback policy.
- Copies filename, inferred version, full path and a stat-derived size to result fields (M:53893–53922). A failed stat is logged but does not immediately reject in the shown branch. No archive-content/model/signature validation is added here.

`FUN_0049868c` / **0049868c**, M:71442–71490, extracts up to eight regex matches **`[0-9]{1,3}`**, converts each with `atoi`, and sums components shifted by successive eight-bit positions. `FUN_00498814` / **00498814**, M:71494–71514, returns 1 iff encoded argument 2 is greater than encoded argument 1. A's equivalent routines are `FUN_004721dc` / **004721dc**, A:42000–42048, and `FUN_00472364` / **00472364**, A:42052–42072. This is permissive digit-run encoding, not strict dotted-version parsing: separators and component count are not enforced, three-digit components can exceed a byte, and eight matches exceed a 64-bit shift-width model. Exact malformed-input behavior is not validated here. Native ordering does **not** repair shell integer `-ge` on dotted strings.

## 2. Network metadata, download and verification

### Metadata is supplied by app-server, not upgrade-server

`FUN_0045ee14` / **0045ee14**, A:34011–34184, initializes the HTTP API with label `upgrade_info`, invokes `FUN_0041b214`, parses a JSON object, requires typed `code`/`msg`, and only accepts code 0 with msg `"ok"` before calling the list parser. Several C++ string receivers/HTTP arguments are elided in pseudocode: complete endpoint/request identity is not reconstructed here.

`FUN_0045ddd4` / **0045ddd4**, A:33690–34007, requires a `result` object, integer `count`, and array `list`; count must be positive. It iterates actual array length, requires a string `versionNumber`, and compares to supplied current version. For an eligible entry it sets success **before** optionally copying `name`, integer `firmwareSize`, `downloadUrl`, boolean `isForce`, and concatenated `updateDescription` entries (A:33857–33984). Those optional fields are not collectively required. The loop does not replace its current-version comparison with the selected candidate; it can overwrite an earlier eligible candidate with a later one, so “maximum version selected” is not established for the cloud list. `isForce` is copied only after the newer-version branch, not shown bypassing that branch.

Two otherwise unresolved literals were read narrowly as public code constants from the saved A ELF: VA/file offset **0x004ae8d0/0x000ae8d0 = `list`**, **0x004ae9ec/0x000ae9ec = `name`**. No referenced configuration contents were opened.

### Downloader wiring and result states

`FUN_00465fa8` / **00465fa8**, A:37389–37599, consumes upgrade-info URL fields and invokes `FUN_0045fe2c` / **0045fe2c**, A:34369–34432, for Linux (target 0) or MCU (target 1). It reuses global `DAT_004f429c`; when both components are present, both can initiate work. The shown path checks URL presence, not a complete trusted metadata record. It sends command **0x45d** with a start-result value 1 after initiating work (A:37577–37595): this is not download/install completion.

`0045fe2c` creates a downloader object, sets URL/destination/callbacks, calls `0041325c` then `00413300`, and stores target type after starting the thread (A:34408–34430). `FUN_00413300` / **00413300**, A:3220–3241, sets the run flag and detaches a thread running `FUN_00411fc8` / **00411fc8**. Cancellation `FUN_004133c8` / **004133c8**, A:3245–3252, only clears that run flag. Actual progress/abort callback `FUN_00411594` / **00411594** is **bad-instruction/truncated** (A:2675–2684), so exact progress, timing and abort return semantics remain open.

In downloader `00411fc8` (A:2893–3199):

1. Open destination-directory `download_temp.gz` in `wb`; failure invokes callback state **2** (A:2953–2976).
2. Set curl header/body/progress callbacks and perform the transfer (A:2980–3029). Numeric options **0x40=0**, **0x51=0** (A:2989–2990) correspond to disabling peer and hostname verification in libcurl. The visible settings also include `0x2a=0` (response headers excluded from the body output), timeouts `0x4e=0x3c` and `0xd=0xe10`. A fail-on-HTTP-error option is not shown in this setup. Do not invent missing TLS/redirect/protocol restrictions from imports. No publisher-signature decision follows from any curl/SSL import.
3. `FUN_00411f60` / **00411f60**, A:2880–2889, forwards data to `fwrite` and returns its item count. `fclose` result is ignored. A zero curl result proceeds; the shown routine does not fetch/check HTTP response status or compare the API's declared `firmwareSize` to exact saved bytes (A:3040–3046).
4. Construct a destination using header-supplied filename; run a shell move plus sync, then compute a local file CRC64 and compare its decimal string to a response-header CRC string (A:3057–3155). Move helper failure is only logged. Narrow saved-ELF constant reads bind A VA/file offsets 0x004a9128=`/`, 0x004a912c=`mv `, 0x004a9130=space, 0x004a9134=single quote (file offsets are VA minus 0x00400000). This identifies command construction, not a proof that shell quoting is safe.
5. CRC equality emits downloader state **0**; mismatch emits **2**. Nonzero curl result emits **3** when the run flag has been cleared, otherwise **2**; final cleanup attempts to remove the temporary path (A:3121–3195). Curl initialization failure leaves `local_600` not visibly initialized in this export; do not claim a deterministic failure result for that edge.

`FUN_0041166c` / **0041166c**, A:2688–2876, recognizes `Content-Disposition:` with exact `attachment;filename="` syntax and stores a URL-decoded name (plus becomes space; percent decoding via `0041133c`, A:2623–2671). Alternatively it recognizes **`x-oss-hash-crc64ecma: `** and stores its value. It does not impose a basename/traversal/metacharacter allowlist in the shown routine. Header/body sizes are not consistently represented in the string operations; this is not a validated robust header parser.

The local hash routine `FUN_0046362c` / **0046362c**, A:35962–36032, starts an accumulator at zero, reads the local file and feeds read bytes to `FUN_004634c0`; A:3104–3124 formats the result and compares to the header string. This is a transfer-integrity CRC path, **not a signature or independent trusted digest**. File read/error and exact CRC polynomial/implementation equivalence have not been independently exercised in this pass.

`FUN_0045f6f0` / **0045f6f0**, A:34188–34312, maps downloader state 0 to firmware state **1**, progress 100, then sends the path as command **0x3ec**, origin **0x10**. State 2 maps firmware state **3**, progress 0; state 3 maps firmware state **10**, progress 0. `FUN_0045fc30` / **0045fc30**, A:34316–34336, maps progress callbacks to firmware state **2**. The terminal cases delete/reset the downloader pointer. M `FUN_00480d70` / **00480d70**, M:61079–61092, forwards 0x3ec as **0x196e** toward the upgrade manager, which gates the install as above. The initial start acknowledgement and downloaded-path handoff must not be conflated.

## 3. IPC contract and execution/status handoff

### Queue and shared-state plumbing

- `pdr_403e70` / **00403e70**, U:1037–1103, opens manager queue **0x10540ec** and executor queue **0x1054113**, both flags **0x3b6**, drains pending executor messages, sends startup notification, then loops receiving. M `pdr_476404` / **00476404**, M:54999–55065, opens the same queues with reciprocal roles. No per-transaction queue or authenticated sender channel is established here.
- `FUN_0040345c` / **0040345c**, U:769–784, sends command **0x644**, type 1, origin **0x37**. M responds by sending **0x645** (`FUN_004734a8` / **004734a8**, M:53664–53679; routing M:54962). U:970–987 opens `/device_state_sem` and `/device_state_shm`, copies shared state, then copies a version-information prefix into its globals. This notification is **state synchronization**, not permission to flash or a publisher-trust check.
- U `FUN_004031b4` / **004031b4**, U:679–720, and `FUN_00403308` / **00403308**, U:724–765, send with flag **0x800** and return failure for invalid queue/send failure. Their relevant callers do not establish an acknowledgement/retry protocol. `FUN_00406880` / **00406880**, U:2340–2374, sem-waits, bounded-copies the mapped shared state and sem-posts. That semaphore protects a state copy, **not the complete update transaction**.
- Command **0x640** unpacks a dialogue and answers **0x641** (U `004034a4`, U:925–957); command **5000** is a manager-test dialogue (U:992–1006). These are distinct transmitted command values, not analyst dispatch indices.

### Coordinator and per-component outcomes

`pdr_404104` / **00404104**, U:1107–1435, launches threads for each nonempty component path, reports **0x643** to the manager with per-component status **8** (running), joins each requested worker, maps a returned string containing `true` to status **7**, otherwise **9**, and sends final **0x643** (U:1225–1431). All selected workers are started before joins; this is not a sequential compatible-set commit. No independent final all-components-success requirement is shown. Thread-create failures are logged but execution continues toward joins/string inspection; exact failure behavior is unverified. The coordinator detaches itself on completion.

Linux worker `pdr_402b10` / **00402b10**, U:519–625:

- Runs an initial `sync`, gets the local-updater command through `FUN_004094d8` / **004094d8** (U:4312–4318); initialization `FUN_00407710` / **00407710**, U:3013–3015 binds it to **`/etc/ota_bin/local_ota_update.sh`**.
- Constructs command format `%s '%s'`, captures stdout through `FUN_00405c2c`, splits on newline, and succeeds on **any line containing `ota update ok`** (U:559–624). No such line returns thread result `false`.
- **Argument-recovery limitation:** U's function prototype omits the thread path argument and several varargs operands, and has a synthetic large-stack pointer (U:521,544,561,571). Caller U:1241 passes the path; command format/getter and stdout decision are explicit, but exact path-register/stack ABI and safe capture bounds are not proven by this C alone. Do not silently reconstruct missing arguments as if they were recovered.

Command helper `FUN_00405c2c` / **00405c2c**, U:1938–1959, calls `popen(...,"r")`, reads up to the caller's requested capacity, calls **`pclose` but discards its return**, removes the last newline, and returns 1 if the pipe opened. It does not test `fread` length/error or ensure termination after a capacity-sized read. Thus native success has no child-exit-status predicate. An initial sync before the updater does not prove durability of writes performed later.

Host MCU worker `pdr_402364` / **00402364**, U:328–515, copies the supplied file to `/usr/data/mcu.bin` (getter `pdr_4092f8`, **004092f8**, U:3912–3918; initializer U:2960), runs the SWD trigger, sleeps, and polls progress. Getters `pdr_4095ec` / **004095ec** and `pdr_4095f8` / **004095f8**, U:4542–4561, resolve the strings initialized at U:3040–3041: write `1` to `/sys/devices/platform/swd/swd_update`, read `/sys/devices/platform/swd/update_progress`. Copy/trigger command failures only log (and helper success is merely pipe-open success). Progress **substring `100`**, not an exact numeric equality/MCU readback, gives `true` (U:465–514). After groups of unsuccessful polls it retries trigger with two boolean phase flags; a later exhausted phase returns `false` (U:401–464). No reliable wall-clock upper bound follows without executed scheduler/command behavior.

Nozzle worker `FUN_00402350` / **00402350**, U:317–324, and bed worker `pdr_403054` / **00403054**, U:629–636, **immediately `pthread_exit("false")`**. These are actual recovered stub behaviors for this binary's explicit component path, not missing PDR bodies and not proof that startup's separate MCU updater cannot update those MCUs.

## 4. What the manager does with reported success

M `FUN_00474018` / **00474018**, M:54603–54926, consumes 0x643 component status fields. Linux status **7** creates an upgrade restart record (`upgrade=1`, previous `sysVersion`), removes several persisted override paths, preserves `printer.cfg` temporarily while clearing the printer-config directory, and marks a reboot-needed boolean (M:54628–54749). These command results are not used to prove transactional cleanup. Paths were followed only as code references; actual private configuration was not read.

Each component status 7 or 9 clears the busy byte and sets device state 0 (M:54766–54865). Any successful MCU sets another boolean; “restart klipper” is logged at M:54887–54895, but **no corresponding restart call is visible in that branch**. Do not turn that log into an observed/effective restart. Status protobuf bytes are forwarded to other managers as **0x1392** (M:54867–54886). Linux success emits **0x138b** toward the system manager (M:54896–54922); M:42210–42211 dispatches that command to `FUN_00459bdc` / **00459bdc**, whose body sleeps and runs **`sync && reboot -f`** (M:41085–41117). This is a static reboot call chain, not an observed reboot.

`FUN_00472988` / **00472988**, M:53340–53579, reads the restart record on startup, sends reboot synchronization **0x139e**, waits for version information, compares old/current native-encoded versions, conditionally requests an AI-setting migration across `1.3.2.22`, then removes the record. Record presence is not flash readback, verified boot or a trial-slot promotion protocol.

## 5. Comparison with prior shell findings / closure ledger

| Earlier unknown/finding | What closes now | What remains |
| --- | --- | --- |
| Upgrade-server bodies omitted by old export | Executor dispatch, Linux/SWD workers, coordinator and status/queue paths recovered from PDR export, with addresses above | Two PDR overlaps; malformed C++/MIPS argument recovery and indirect/runtime completeness remain |
| `ota-gaps.json` G01: authenticity and model binding | Direct executor accepts supplied paths; cloud download has response-header CRC64; local discovery uses hardware substring/base version; no added signature predicate in these traced branches | **G01 remains partial/open end-to-end.** Publisher trust anchor, signed ranges, ota_file/boot-chain authenticity and all-entrypoint model binding are not established. TLS imports do not close it |
| G03 / F01–F02: can bad writes/selector failures report success? | Native result propagation is now explicit: stdout phrase → thread `true` → status 7 → manager cleanup/reboot path; pclose status discarded | Existing shell marker/write/selector bugs are **not fixed or disproved**; no destination readback/hardware failure test |
| G05: dotted version ordering | Native digit-run encoding and local downgrade floor recovered; cloud newer-candidate branch identified | Native parser is permissive, local downgrade can be allowed, shell `-ge` remains broken/undefined for dotted operands; no reliable universal anti-rollback policy |
| G11: upstream serialization | Normal master entrypoint gates print state and busy byte | Executor repeated requests/shared buffer, independent shell invocation and global downloader reuse remain; no universal lock/path-safe workspace closure |
| G02 / G04 / G06: selector, compatibility, bounds | Native adds no demonstrated partition readback or compatible-set commit to traced shell handoff | Bootloader parser, automatic rollback, compatible partial boot set, exact capacity/size guarantees remain open |
| G07: shared overlay/MCU rollback | Native status-7 path itself mutates shared configuration; explicit host SWD update is independent of Linux A/B slot | Complete state/MCU rollback policy and tested recovery remain open; explicit nozzle/bed worker stubs do not replace startup update analysis |
| Payload verification checkpoint | Existing independent evidence verifies 6 images / 261 chunks and matching saved references (`ota-payload-verification.md:5,108–110`; `evidence/parent-verification/ota-independent-summary.json:4–8`) | This is inherited evidence, not rerun here; byte consistency is not publisher authenticity, safe flashing or recovery |
| G08–G10, G12 | No closure claimed by this native pass | USB/UART unbrick demonstration, image provenance/compression/CI gates and existing-doc corrections remain separately tracked |

### Principal static risks newly localized

1. **Success amplification:** shell's success phrase can authorize native success and reboot preparation despite ignored writer/selector/child results. Evidence: O `local_ota_update.sh:597–601`; U `00402b10`:583–624, `00405c2c`:1947–1958; M `00474018`:54628–54749,54896–54922.
2. **Untrusted filenames/paths cross shell boundaries:** URL-decoded response filename reaches a move command; executor path bytes reach `%s '%s'` command construction without a recovered quote-escaping/length policy. Evidence: A `0041166c`:2814–2871, `00411fc8`:3057–3093; U `004034a4`:843–900, `00402b10`:559–572. This is a static injection/path-safety concern, not a demonstrated remote exploit.
3. **Serialization is local policy, not a system invariant:** master busy check exists but direct executor requests create unguarded coordinators sharing mutable paths; manager clears busy per terminal component. Evidence: M `004732bc`:53593–53623; U `004034a4`:843–910; M `00474018`:54766–54865.
4. **Transport checks are not firmware provenance:** observed CRC64/MD5/encryption helpers and even a correctly authenticated TLS connection would not independently establish signed firmware. A's recovered downloader additionally sets peer/host verification options to zero. No claim of global signature absence is made.

## Deliverable verification

A local standard-library checker successfully parsed the JSON, checked unique evidence IDs and every evidence link, verified all **26 function/address/line-owner references** against export headers, and rechecked all three export hashes/function counts. It reported **5 bounded questions answered, 10 residual gaps, 12 prior-gap dispositions**. This validates report indexing/provenance, not runtime behavior or the completeness of decompiler recovery.

## Remaining acceptance gates

Machine-readable details are in `upgrade-native-gaps.json`. Priority offline follow-up: repair/inspect the downloader progress-callback body and omitted Linux-worker argument ABI using an isolated owner-approved analysis scope; independently decode exact protobuf descriptors and remaining URL/parser arguments; trace public metadata trust and ota_file/bootloader acceptance boundaries; model native/shell status and concurrent-request failures without vendor execution. Any future device observation, reboot, MCU operation or recovery experiment requires **explicit renewed live authorization**. Acquisition/export coverage, recovered semantics, offline byte verification, authenticated publisher provenance and hardware-safe installation are separate gates.
