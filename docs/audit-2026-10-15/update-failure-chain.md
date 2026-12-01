# Update failure-propagation review

## Scope and evidence type

This review accompanies the owner's request for deeper tests of update false-success handling. All work for this request is off-printer. No SSH/API/serial requests, updater invocation on the device, hardware activation, service control, reboot, flash or selector write is authorized or performed by this investigation. Offline tests must intercept process/device effects and use scratch-only fixtures. Native emulation and host-shell fixtures are not live firmware/hardware tests.

The source findings below were independently re-read by the parent investigator. Dynamic results belong to the separate native and shell fault-test reports and must be verified before acceptance. No replacement updater or on-device patch is delivered here.

## The problem is not only discarded child exit status

The saved `dumps/active-1.3.3.46/rootfs/etc/ota_bin/local_ota_update.sh` lines 597–606 execute the selected-update success branch in this order:

1. Print `ota update ok` (line 598).
2. Call `local_set_next_boot_device` (599).
3. Call the success callback (600).
4. Exit 0 (601).

There is no intervening status check. Thus even adding a native child-exit check would not make this path reliable: the stock parent explicitly exits successfully after a selector function failure, unless another independent terminating condition intervenes. Emitting success before commit is a distinct defect from incorrectly interpreting a nonzero child status.

`ota_local_method.sh` lines 116–135 add another independent layer: a selector read failure returns 1, but the result of `mmc_write_str` at line 132 is discarded and followed by an unconditional `return 0` at 134. A caller cannot detect selector-write failure merely by starting to check this function's current return value. Neither statement establishes what a real failing flash write would do electrically or whether a separate recovery path exists.

## Payload-consumption markers are not verified destination writes

`ota_img_data_provider.sh` lines 133–147 obtain a chunk size, call `cat`, create the chunk `.done` marker, increment the declared byte total and create `.ok` when that total is greater than or equal to the requested total. The `cat` result is not checked; accounting uses the chunk's reported size, not bytes successfully written to the destination. Missing-input and explicit-quit paths do have failure exits, which are needed as negative controls.

`ota_update_kernel.sh` and `ota_update_rootfs_squashfs.sh` lines 17–33 invoke the provider with destination redirection, check its overall status and markers, then return 0. They do not independently recover a discarded internal `cat` status or read back/hash the written destination in these bodies. These wrappers are inspected as data only, never executed in the tests.

The parent polls `.ok` before `.failed` in `local_ota_update.sh` at lines 483–491 (kernel), 526–534 (rootfs), and 570–578 (RTOS). Both-present fixtures test that explicit ordering; they do not prove stale/conflicting markers occur in normal installations or establish the probability of a race.

## Native success amplification

The actual saved upgrade-server helper at 0x00405c2c calls `pclose` at 0x00405c70 but does not branch on its return. The next call overwrites the result, and the normal pipe-open path returns 1. Instruction evidence is in `evidence/update-abi/upgrade-server-instructions.txt` and the exact ABI/buffer layout in `update-abi-followup.md`.

The Linux worker at 0x00402b10 accepts a substring match for `ota update ok` and exits its pthread with `true`. The coordinator maps that string to Linux component status 7. The manager's status-7 cleanup and reboot path is statically traced in `upgrade-native-review.md` sections 3–4. The new tests must stop before manager/cleanup/hardware behavior: reproducing a worker's success return is not observing a real reboot or demonstrating a full physical-device exploit.

## Required distinction in the final test verdict

- Exact native instruction emulation with intercepted libc/process dependencies can establish the worker's decision for supplied stdout/status fixtures. It does not execute the printer's libc, kernel, updater process or hardware.
- Exact selected stock shell bodies with explicitly stubbed dependencies can establish their error/marker propagation under injected return statuses. Bash-host behavior is not a complete Buildroot/BusyBox runtime equivalence claim.
- A composed shell-output-to-native-worker test can strengthen the propagation evidence but remains isolated from real flashing and manager effects.
- Full-capacity stdout tests must distinguish reads crossing the declared buffer, missing guaranteed termination, and a proven crash. One does not automatically establish the other.
- Publisher authentication, verified writes, durable commit and recovery remain separate from archive CRC/MD5 consistency or the presence of a success message.

## Minimum remediation contract, not an implemented patch

A future replacement should fail closed on producer/write/close/sync/readback/selector errors; account for exact successfully written bytes; verify destination bytes independently; reject conflicting/foreign transaction markers; commit and read back the paired-slot selector before reporting success; and carry a bounded structured result plus checked child status instead of trusting a substring. Native capture must reserve termination space, honor read counts/errors and explicitly handle truncation. Configuration cleanup/reboot must depend on verified commit, not merely reported text. Checking `pclose` alone, changing `.ok` polling order alone, or moving the printed phrase alone is insufficient to fix all the separately identified layers. None of these changes has been applied to the printer.
