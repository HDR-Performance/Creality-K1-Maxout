# Renewed live read-only findings

## Authorization and method

The owner explicitly renewed printer communication and requested deeper inspection. SSH reconnected with the original pinned ECDSA host key; the short identity command succeeded as root with Linux 4.4.94. Work remained read-only: no vendor utility execution, service control, MCU requests, API control messages, motion/heating/laser activation, reboot, configuration change or storage write.

Boot comparison ran on the printer in bounded Python processes with `-B`. Public reference bytes were supplied over SSH stdin into memory; raw live boot bytes, disk GUIDs, identity/calibration, keys and environment were not transferred. Only hashes, difference positions and tightly validated public-format build banners were returned. The first-partition start was checked before the bounded user-area boot reads; identity partition contents were never opened.

## 1. Installed boot components are now bound to the recovered code

Initial full-range SHA-256 checks did not match the published 1.3.3.5 board image. A subsequent exact byte comparison localized the differences:

| Component range in user-area boot prefix | Different bytes | Differences outside its build banner |
|---|---:|---:|
| SPL: 0x4400–0x8c00 | 8 | 0 |
| Main U-Boot: 0xa400–0x33d48 | 8 | 0 |

Both live banners say **Jun 18 2024 — 20:05:40**; the public reference banners say **Jan 11 2024 — 18:54:08**. Format and exact banner boundaries were validated before disclosure. After replacing only those explicit banner ranges with equal-length zero bytes, each component's live/reference SHA-256 matched. All other bytes in each compared component are equal, not just a selected instruction sample.

This is stronger than matching filenames or a product version, but is **not whole-image byte identity**. GPT metadata and unexamined boot/environment/ROM/fuse regions are separate. The original unnormalized live/reference digests are retained, not replaced by the normalized comparison.

Consequently, the static code/data findings in public-bootloader-review.md now have an explicit live component-byte binding, except for build-banner text. They establish code that can implement the observed layout; they do not record an executed boot trace or all ROM/RTOS/runtime policies.

Evidence:

- evidence/live-resume-20261015-092014/boot-ipc-mcu.json
- evidence/live-boot-diff-20261015-092120/comparison.json
- evidence/live-boot-binding-20261015-092218/binding.json
- Repository-root evidence/public-bootloader/ analysis; public-bootloader-review.md

## 2. Current selector and active kernel agree with the recovered slot path

The selector's recognized value is `ota:kernel2`; current kernel command line selects `/dev/mmcblk0p8`. A bounded read of the corresponding active `/dev/mmcblk0p6` legacy image header found:

- Valid legacy magic and header CRC32.
- OS ID 5, satisfying the recovered SPL's Linux-path predicate.
- Architecture ID 5; image type 2; compression field 0.
- Payload length 4,083,712 bytes.
- Load and entry addresses both `0x80f00000`.

The recovered code selects `rtos2`, `kernel2`, and the partition-8 rootfs command line for the recognized selector prefix. The live header supplies inputs consistent with the SPL direct-Linux branch. This does **not** show that every runtime flag/path takes that branch, establish current payload CRC from this header-only read, or prove ROM/fuse authentication and rollback. No boot attempt occurred.

The earlier finding remains consequential: main U-Boot has legacy-image CRC helpers, but their existence does not establish that SPL's direct-Linux path invokes them. No automatic health-checked alternate-slot retry was recovered in that traced SPL path. This is a bounded code finding, not a universal claim that the printer has no safety/recovery mechanism anywhere.

Evidence: evidence/live-kernel-binding-20261015-092636/header.json and public-bootloader-review.md.

## 3. Full permitted-root rescan found no drift

A fresh, timestamped scan repeated the earlier reviewed immutable/effective-code inventory at reduced process priority. Original baselines were preserved.

- 9,318 immutable regular files; 9,185 hashed; 133 excluded sensitive/configuration files.
- No added or removed immutable paths.
- No recorded metadata, exclusion, error, immutable-hash or effective-hash changes relative to the previous inventory.

This statement applies to the precise inventory boundary. Effective-added files absent from `/rom`, excluded content, runtime state and userdata add-ons are not silently covered by that claim.

Evidence: evidence/live-rescan-20261015-092432/comparison.json and filesystem-manifest.json.

## 4. Peripheral version claims observed without controller requests

Only the existing host-maintained `/tmp/.mcu_version` record was read, retaining version fields and excluding serial/path fields:

- main: `mcu0_120_G32-mcu0_004_000`
- bed: `bed0_110_G21-bed0_004_000`
- nozzle: `noz0_120_G30-noz0_003_000`

These are startup-script version claims, **not independently attested controller flash identity**. No mcu_util, laser utility, serial transaction or firmware update was run. Packaged application images/dictionaries and actual installed controller bytes remain different gates.

Evidence: evidence/live-resume-20261015-092014/boot-ipc-mcu.json.

## 5. Actual local IPC permissions observed

Existing filesystem metadata showed root ownership and modes:

- `/tmp/ai_server_uds`: 0755, socket.
- `/tmp/klippy_uds`: 0755, socket.
- `/tmp/sys_sock`: 0755, socket.
- `/var/run/ubus.sock`: 0666, socket.

The message-queue metadata also exposes queues with 0666 permissions. No message contents were read, no queue messages injected, and no authorization bypass tested. Broad local permissions are an audit lead, not proof of remote reachability, accepted privileged commands, or exploitability. Directory/namespace/capability and application policy remain separate boundaries.

Evidence: evidence/live-resume-20261015-092014/boot-ipc-mcu.json.

## 6. Effective-userdata software is no longer represented only by factory firmware

Collected and independently hash-verified **95 explicitly selected software files**: Python source from the actual Moonraker and Obico package directories, plus the running nginx executable path. Acquisition excluded configs, logs, databases, credentials, identity/calibration and user print files; links were not followed. Source was not imported or executed. Vendor/software bytes remain in the private sibling work tree rather than the source repository.

This advances the userdata add-on boundary but does not establish deployment-specific authentication/trusted-client values. A source-only follow-up is reviewing actual endpoint/authentication/bridge semantics; configuration-dependent exposure remains unknown until permitted evidence resolves it.

Evidence: evidence/live-addon-code-20261015-092330/manifest.json. Private code root is recorded there.

## What remains incomplete

Installed-component byte binding significantly advances the bootloader gate; it does not close ROM/fuses, environment, all RTOS behavior, rollback/recovery or hardware validation. Full native UI/probe/LiDAR numerical semantics, end-to-end update authenticity, effective add-on policy and reproducible independent builds remain open. Read-only authorization is not flash or hardware-test authorization.
