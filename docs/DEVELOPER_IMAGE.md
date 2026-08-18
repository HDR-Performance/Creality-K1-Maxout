# Maxout Developer Image 0.1

## Purpose

Developer Image 0.1 is an incremental compatibility build based on the owner's known-working K1 Max `1.3.3.46` root filesystem. It preserves Creality's MCU, touchscreen, camera, and LiDAR services while adding a reproducible Maxout configuration layer.

It is not yet approved for flashing.

## Initial behavior

- Standard Klipper/Moonraker workflow suitable for OrcaSlicer
- KAMP adaptive meshing, Smart Park, line purge, and object exclusion provisioned by default
- Existing hardware pin definitions and Creality LiDAR services preserved
- Maxout files isolated under `/usr/share/maxout` and `/usr/data/maxout`
- Existing `printer.cfg` backed up before Maxout first modifies it
- Unknown base images rejected unless the builder is explicitly overridden

KAMP integration is sourced reproducibly from Guilouz's GPL-3.0 Creality Helper Script at commit `b46787a61b3ce2f04ec04d115a73a46c26814057`. Upstream KAMP is separately pinned in `build/dependencies.lock` for later migration.

## Build environment

The builder requires Linux with `git`, `squashfs-tools`, `awk`, and `sed`:

```sh
sudo apt-get install git squashfs-tools
tools/build_maxout_image.sh --base /private/path/rootfs-1.3.3.46.squashfs
```

The known baseline is SHA-256:

```text
7d13a32a3e190fb538a7dd90e849b3d883eb946078eff7389b97a8126a636256
```

Raw vendor firmware must remain outside Git.

## Flashing gate

Do not write the generated image until:

1. official USB recovery has been tested;
2. UART access and the boot log are documented;
3. inactive-slot boot behavior is proven;
4. thermal shutdown and MCU-loss behavior are tested;
5. the generated filesystem is checked for size, ownership, links, device nodes, and required services;
6. a one-command rollback procedure is available.

## Deliberately preserved components

The first image does not remove `master-server`, `display-server`, `cx_ai_middleware`, camera services, or MCU firmware. Removing those now would disable features before their local interfaces are understood. Creality cloud and OTA replacement will be isolated in a later test image after service dependencies are traced.
