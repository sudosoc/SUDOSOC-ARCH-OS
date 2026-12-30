# Hardware

What SUDOSOC OS has been seen running on. "Not tried" means just that: it may
work, and nobody has looked.

| Machine | State |
|---|---|
| VMware Workstation | Works, with 3D turned on. Android does not draw there. |
| QEMU and KVM | Works. Every change is started there by an automatic test. |
| Laptops and desktops | Not tried yet. |

## Parts

| Part | State |
|---|---|
| Intel and AMD processors | Their corrections are installed by themselves. |
| NVIDIA, GTX 16 and RTX 20 or newer | The driver is installed by itself. Not tried yet. |
| NVIDIA, older cards | Arch has no driver for them any more. The open nouveau driver is used. |
| ASUS laptops | Fans, lights and charging through ROG Control Center. Not tried yet. |
| Hibernating | Works in the automatic test, with GRUB and btrfs. Other machines: turn it on and try it once. |
| Android | Intel or AMD graphics. Not in VMware, not in WSL. |

## Tell us about yours

Run this and send what it prints, with the name of the machine and what worked:

```
sudosoc hardware
```

Open an issue on [GitHub](https://github.com/sudosoc/SUDOSOC-ARCH-OS/issues/new).
