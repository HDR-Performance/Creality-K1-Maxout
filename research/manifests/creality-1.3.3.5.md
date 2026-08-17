# Creality 1.3.3.5 reference artifacts

Source: `https://github.com/CrealityOfficial/K1_Series_Klipper/releases/tag/V1.3.3.5`

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| `CR4CU220812S11_1.3.3.5.ingenic` | 142951851 | `b43382d5ef47c457d67caab83b185720b41f738f4653f4f6a0aa758cb9c39546` |
| `CR4CU220812S11_ota_img_V1.3.3.5.img` | 130539786 | `fad36835c965079ab37de8dcf7d6db520c3f7a306c585b7a764cf40712a6d20a` |

Observed container details:

- `.ingenic`: ZIP-compatible bundle containing Ingenic flashing tools/configuration and `images/rootfs.squashfs`
- OTA `.img`: 7-Zip signature; encrypted archive header
- Extracted `rootfs.squashfs`: 127692800 bytes
