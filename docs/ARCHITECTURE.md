# Architecture notes

## Verified live system: firmware 1.3.3.46

| Layer | Observation |
| --- | --- |
| SoC | Ingenic X2000 family, MIPS |
| Kernel | Linux 4.4.94, build `#392` |
| Userspace | Buildroot 2020.02.1 |
| Root | SquashFS mounted read-only at `/rom` |
| Writable system | ext4 `/dev/mmcblk0p9` mounted at `/overlay` |
| User data | ext4 `/dev/mmcblk0p10` mounted at `/usr/data` |
| Klipper | `/usr/share/klipper` |
| Moonraker | `/usr/data/moonraker` |
| AI/LiDAR | Creality middleware and proprietary user-space components |

The observed kernel command line selects `/dev/mmcblk0p8` as the active SquashFS root. The eMMC exposes ten normal partitions plus boot and RPMB devices. Partition roles must be verified from GPT data before any write operation.

## Service topology

```mermaid
flowchart LR
    UI["display-server / web-server"] --> Master["master-server"]
    Master --> Klipper["Klipper host"]
    Klipper --> MCU["Motion-control MCU"]
    Master --> AI["cx_ai_middleware"]
    AI --> Lidar["LiDAR / point-cloud interface"]
    Camera["Camera services"] --> AI
    Moonraker["Moonraker"] --> Klipper
```

Observed AI/LiDAR executables include `cx_ai_middleware`, `ai_capture`, `ai_engine`, `cx_ai_crypto`, and `lidarCalib`. Static strings show operations for laser calibration, point-cloud level and acquisition, flow detection, and pressure-advance results. These observations identify interfaces; they do not establish source-level behavior.

## Published 1.3.3.5 recovery bundle

The official `.ingenic` asset is a ZIP-compatible Ingenic flashing bundle. Its configuration describes this primary layout:

| Component | Offset |
| --- | ---: |
| U-Boot | `0x00000000` |
| Kernel | `0x00100000` |
| RootFS | `0x00900000` |
| Reserved kernel 2 | `0x13500000` |
| Reserved rootfs 2 | `0x13d00000` |
| OTA | `0x26900000` |

The included root filesystem is SquashFS. The separate OTA `.img` begins with a 7-Zip signature and reports an encrypted archive header to standard archive tooling.

## Unknowns

- Exact GPT partition names and A/B selection behavior on 1.3.3.46
- Bootloader verification or signing requirements
- OTA archive password/key derivation and signature checks
- MCU firmware provenance and update path
- LiDAR transport, calibration data format, and stable IPC contract
- Differences between the 1.3.3.5 root filesystem and 1.3.3.46
