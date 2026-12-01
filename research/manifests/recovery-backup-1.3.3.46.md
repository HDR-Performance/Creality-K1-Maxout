# Recovery backup manifest: K1 Max 1.3.3.46

Captured read-only on 2026-08-17 and verified after transfer. Raw images remain private under the ignored `dumps/` directory.

## Coverage

- first and last 2 MiB of the eMMC, including GPT structures
- eMMC boot areas `boot0` and `boot1`
- `ota`, `sn_mac`, both RTOS slots, both kernel slots, both rootfs slots, and `rootfs_data`
- kernel command line, mount table, OTA metadata, and `fdisk` output

The `userdata` partition and authenticated RPMB region are deliberately excluded. User configuration was backed up separately with credentials and personal records excluded.

## Active baseline

- Active selector: `ota:kernel2`
- Active kernel: `mmcblk0p6`
- Active rootfs: `mmcblk0p8`
- Active RTOS: `mmcblk0p4`
- Extracted active SquashFS bytes: 132,882,432
- Extracted active SquashFS SHA-256: `7d13a32a3e190fb538a7dd90e849b3d883eb946078eff7389b97a8126a636256`

## Compressed image SHA-256

| Artifact | SHA-256 |
| --- | --- |
| GPT head | `d71999ab9d60e3d6029b0ba8dd3092be7d1ad581da49fad83d73c16a42a41061` |
| GPT tail | `743ea25f9001a539e35a5890de5ab7f795a323eb71dd30d5640856412b624584` |
| `boot0` | `e98592150926af8eb8aad6b9219767e0fd34597007563328fa0d2952123b005b` |
| `boot1` | `e98592150926af8eb8aad6b9219767e0fd34597007563328fa0d2952123b005b` |
| `mmcblk0p1` (`ota`) | `c9cf0c197d25d42fb5f002e01d331f9032fefc6ee29800a6d8991c6b4c0db234` |
| `mmcblk0p2` (`sn_mac`) | `b70e66077aa3289f03974ad883ba1b8b92f895dccd4e87c39041fcb53a2b9326` |
| `mmcblk0p3` (`rtos`) | `0dbc1c0895f2b9a61b173f9e33ec95912860a0408b378dd677332eafe90b0245` |
| `mmcblk0p4` (`rtos2`) | `d1488716cea148e2d35ce7e55e9d1060066174b667cc6e9e8e1cedd73173cc01` |
| `mmcblk0p5` (`kernel`) | `7c739523d1bef6948c54344306cdbf4292d85614d0d2639f466556a82eab5fd6` |
| `mmcblk0p6` (`kernel2`) | `b9d6ffc4e446b4918e5dae4e16ce41b40acb1a14c7a35738a5b9b81394c720a0` |
| `mmcblk0p7` (`rootfs`) | `de48cf599a6a2e26e9c33d44486857283774079f2dee1c03a914d7d9e99321e0` |
| `mmcblk0p8` (`rootfs2`) | `9e81ac0e4ca2aad56ac37a21b972b6af7e344cc48669c654dd751586272c62be` |
| `mmcblk0p9` (`rootfs_data`) | `0ba9419ee96c59ba599b5a36e91c316a1ae37c5827a3c2ac4ddf26f56ddafb21` |
