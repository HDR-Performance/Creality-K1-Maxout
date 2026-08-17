# Live K1 Max 1.3.3.46 snapshot

Captured read-only over pinned SSH on 2026-08-17. Raw files and vendor binaries remain under the ignored local `dumps/` directory and must not be committed.

## System

- Board: `CR4CU220812S11`
- Firmware: `1.3.3.46`
- Hostname: `K1Max-BB40`
- Kernel: Linux `4.4.94`, build `#392`
- Userspace: Buildroot `2020.02.1-g44446e8deb-dirty`
- Architecture: MIPS, 32-bit
- Active root: `/dev/mmcblk0p8` (`rootfs2`)
- Observed boot selector: `ota:kernel2`

## Private snapshot

`k1-maxout-1.3.3.46-files.tgz`

- Bytes: 46,038,820
- SHA-256: `b0e1e4fee436b1b96d90b74407c7cea13e48a9e7c8187c630490827a7bd72103`
- Excluded: Wi-Fi configuration, cloud/user records, Obico credentials, print files, and print history

## Notes

The live writable overlay contains community-installed components, so this snapshot is a reference for the owner's working printer rather than a pristine factory `1.3.3.46` image. The read-only base partitions must be captured separately for a clean vendor comparison.
