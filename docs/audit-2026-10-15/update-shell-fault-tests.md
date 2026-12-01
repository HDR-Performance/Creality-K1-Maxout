# Local exact-stock-shell UPDATE fault tests

## Outcome and boundary

The final batch passed **4 unittest groups covering 20 local Bash executions**. These tests intentionally assert the observed stock behavior, including false-success behavior; green does **not** mean the updater is safe.

This is execution of exact saved shell code with explicitly mocked dependencies on Windows-host Git Bash, **not printer execution, hardware execution, native-writer emulation, or an end-to-end firmware update**. No printer communication, full updater, update writer wrapper, service command, device access, or vendor executable was used. No cross-process native propagation is demonstrated by this suite. In particular, data-provider markers and parent poll markers are tested independently, not by connecting a provider to a writer.

## Safety gate

Before executing, the full provider and the exact selector/tail/poll ranges were read and reviewed. The harness pins the complete source SHA-256 before every extraction; a mismatch stops that case. Original files are unchanged, with the same hashes checked after the final batch.

- Each case gets a fresh directory under the literal active-profile scratch root `C:/Users/db524/AppData/Local/hermes/profiles/printer-firmware/cache/scratch`, not an environment-derived temp root. Fixture names are fixed relative literals. Retained JSON includes that directory and before/after fixture size/hash and after-file content. Scratch fixtures may later be automatically pruned; evidence JSON persists.
- Bash receives `--noprofile --norc`, an explicit minimal environment with `PATH=''`, no `BASH_ENV` or inherited shell functions, null stdin, captured stdout/stderr, and a five-second subprocess deadline. Bash was resolved using `shutil.which('bash')`. Actual identity: `GNU bash, version 5.2.37(1)-release (x86_64-pc-msys)`.
- Selector and success-tail cases use restricted Bash. Their only non-builtin dependency names are the declared shell functions `mmc_read_str`, `mmc_write_str`, and the harmless callback. No MMC function reads or writes anything; each prints a fake value/event and returns a selected literal status.
- Only the safe data-provider runs under regular Bash, because its real relative marker-file redirects are part of the behavior under test. All operative paths derive from fixed literal `fixture`; input bytes are literal `DATA`, not a user package. `ls`, `cat`, and `sleep` are declared shell functions. The review found no operative absolute-path command, device operation, source/eval, service action, or shell escape in this immutable provider. Absolute paths in comments are not executed. Sleep has a small invocation limit; all scenarios terminate before it can loop indefinitely.
- Rootfs polling uses restricted Bash, precreated local marker fixtures, a harmless callback, bounded sleep, and **only** lines 524–547. Its initial count is deliberately set to 1 for the timeout control; the stock loop itself is unchanged. The preceding writer launch is never included.
- The parent tail includes **only** lines 597–606. Lines 594–595 and their deletion are never extracted or executed. The selector is separately extracted from lines 116–135 only.

This is reviewed-source isolation, not a kernel sandbox. Regular Bash can in principle access the host; safety here depends on immutable reviewed code, fixed local arguments, no executable lookup via PATH, and complete command-function stubs. There was no safety blocker for these reviewed cases.

## Source identity and retained extracts

All paths below are under `dumps/active-1.3.3.46/rootfs/etc/ota_bin/`.

| Source | Complete source SHA-256 | Executed original line ranges |
|---|---|---|
| `ota_local_method.sh` | `819918ed2fad8c6ad8221bdc9121583e0a91d4d5b07d13dfa6db3b2796370cda` | 116–135 |
| `ota_img_data_provider.sh` | `1c89f81468a9cc798c181802f3bb4467105fa85e2dd62a7ebbbcb0f125e1d53f` | 1–149 (complete safe provider) |
| `local_ota_update.sh` | `fe03beeb02db09fe94d2854176d9a3bd51c546df0917d5258fdf6666ec0f2465` | 524–547 and 597–606, separate cases |

Byte-exact extracts and source/extract hash sidecars are in `evidence/update-fault-injection/shell/extracted/`. Per-case JSON retains the complete actual Bash argument vector, including stub preamble and executed shell text, exact environment, deadline, exit, stdout, stderr, and fixture snapshots. No full parent updater was passed to Bash.

## Observed findings

### Selector: failed write ignored; failed read is not ignored inside the function

`ota_local_method.sh:122–125` checks the selector read status and returns 1 for a mocked read failure (status 9); no write function is called. This **refutes** the claim that the selector function itself ignores read failure.

`ota_local_method.sh:132–134` calls the write and then unconditionally returns 0. With read `ota:kernel` succeeding and write returning 7, the actual function returns 0. The write-failure claim is **confirmed** for the shell function, without claiming any hardware write failed.

Positive controls verify both directions: `ota:kernel` selects `ota:kernel2`; `ota:kernel2` selects `ota:kernel`. Both successful writes return 0.

### Final tail: success is printed before selector; even selector read failure is discarded

`local_ota_update.sh:598` prints `ota update ok` before line 599 invokes the exact selector. Line 600 then calls the harmless success callback and line 601 exits 0 without checking setter status.

For ordered event evidence only, tail tests wrap the exact block with `2>&1`, so mock events written to stderr join stdout in sequence. Separate captured stderr is empty by design. Failed write case:

```text
ota update ok
READ status=0
WRITE ota ota:kernel2 status=7
CALLBACK stop success
```

Exit: 0. Failed read case:

```text
ota update ok
READ status=9
CALLBACK stop success
```

Exit: 0. Thus the read failure is propagated by the selector function but **discarded by this exact parent tail**. This is real shell-to-shell status handling, not a modeled native process chain. The success control exits 0; no selected images control prints `ota not update: no device selected`, callback `no_device_update`, exits 2, and does not invoke the selector.

### Data provider: cat failure still produces done/ok and exit 0

`ota_img_data_provider.sh:136` does not inspect `cat` status. Lines 139 and 144–147 write `.done`, accept the accumulated metadata size, write `.ok`, and exit 0.

| Fixture / dependency behavior | Actual stdout | Exit | Output markers |
|---|---|---:|---|
| 4-byte fixture, declared 4, cat emits `DATA`, returns 0 | `DATA` | 0 | `.done` contains `4\n`; `.ok` contains `ota ok: fixture 4\n` |
| Same fixture, cat emits nothing, returns 1 | empty | 0 | Same `.done` and `.ok`, no `.failed` |
| Same fixture, cat emits `DA`, returns 1 | `DA` | 0 | Same `.done` and `.ok`, no `.failed` |
| Same 4-byte fixture, declared 3, cat emits `DATA`, returns 0 | `DATA` | 0 | `.done` contains `4\n`; `.ok` contains `ota ok: fixture 3\n` |

The `cat` function deliberately supplies the fixture output rather than running host `cat`; the stderr event records its literal status. The actual stock provider executes its unchanged `cat` invocation and following shell statements. This proves its handling of the mocked failure, not an observed operating-system cat failure, write failure, or downstream image corruption.

The oversized case independently checks the physical local fixture is four bytes and reports fake `ls` metadata of four bytes. Acceptance with declared size three follows the actual stock `-ge` test, not equality. It is provider acceptance only, not a claim that another layer accepts a complete oversized update package.

Negative controls all exit 1, create `fixture.failed`, and create neither `fixture.ok` nor `.done`: missing chunk with ready marker; `.quit` with no ready chunk; empty chunk; and `ls` returning 1. These controls demonstrate that the harness does not simply force every run to succeed. The unchanged stock failure marker misleadingly starts with `ota ok:`; marker *name*, not its text, identifies these failures.

### Rootfs poll: success marker wins if both exist

The exact stock loop checks `.ok` at lines 526–528 before `.failed` at lines 530–534. Precreated local fixtures yield:

| Markers before polling | Exit | Observed result |
|---|---:|---|
| `.ok` only | 0 | `rootfs update done`, no error callback |
| `.ok` and `.failed` | 0 | `rootfs update done`, no error callback |
| `.failed` only | 1 | `rootfs update failed`, error callback |
| neither, initial count 1 | 1 | one stub sleep, then `rootfs update timeout`, error callback |

This demonstrates simultaneous-marker decision priority, **not a timing race or a real writer creating both markers**. Only the rootfs loop was executed; other image-specific loops were not tested here.

## Test-first record and reproduction

Tests were written before the harness capabilities. Each capability had a recorded RED failure (`missing local harness capability: selector/tail/provider/poll`), then its own GREEN run. These RED failures verify missing harness capability, not a newly fixed vendor bug. No vendor code was fixed. Final behavioral assertions exercise the exact stock shell with the required mocks.

Run from any cwd:

```bash
python C:/Users/db524/Documents/Codex/2026-08-16/i-w/Creality-K1-Maxout/evidence/update-fault-injection/shell/test_shell_faults.py
```

Final captured result: `Ran 4 tests in 19.424s`, `OK`, exit 0. These are four test groups containing 20 concrete shell case invocations. `manifest.json` enumerates those cases, their retained JSON digests, Python invocation, Bash identity, and final unchanged source hashes. Final logs are `suite.log`; historical `red-*.log` / `green-*.log` preserve the incremental runs. Re-running replaces corresponding case-result JSON with fresh scratch paths; regenerate a result manifest if using a later batch as evidence.

Remaining boundaries: actual firmware `/bin/sh` compatibility, real MMC read/write/durability, native writer status propagation, cross-process timing, real consumer behavior, boot selection after reset, and printer hardware/recovery are not tested. These results must not be described as successful or failed firmware/hardware execution.
