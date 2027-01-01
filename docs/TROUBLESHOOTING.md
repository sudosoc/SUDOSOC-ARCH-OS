# When something is wrong

Start with **Settings > System > Health**. It names the problem and, where
there is one, has the button that fixes it. Without a desktop:

```
sudosoc            # how things stand
sudosoc doctor     # the full report, saved to a file you can share
```

## Start here

**Settings > System > Fix a problem**: say what does not work - sound, internet,
Bluetooth, the screen, the printer, everything slow, no room. It looks step by
step, says what the cause is, and asks before it repairs anything. In a terminal:
`sudosoc fix sound`. When the network goes and does not come back, it offers
itself. Where the room on the disk went, and what can go: *Clean up*, beside it.

## If an update broke something

Ctrl+Alt+F3 if there is no desktop, log in, then:

```
sudosoc snapshot list
sudosoc snapshot restore <name>
sudo reboot
```

It needs snapshots to have been on: [Updates and the way back](RECOVERY.md).

The boot menu also has a spare kernel, for when the usual one does not start.

## If windows do not animate

Settings > Appearance > Motion offering only *None* means nothing accelerates the
drawing: usual in a virtual machine without 3D. Settings > System > Health says
so under *Graphics*, and can turn the animations on anyway.

## If something does not draw

| Where | Way out |
|---|---|
| Desktop | `sudosoc-theme off`, then log out |
| Login screen | Ctrl+Alt+F3, log in, `sudo rm /etc/sddm.conf.d/10-sudosoc.conf` |
| Boot menu | `sudo cp /etc/default/grub.sudosoc-backup /etc/default/grub && sudo grub-mkconfig -o /boot/grub/grub.cfg` |

The installer loads the login theme off screen before selecting it, and keeps
the old boot menu unless the new one is generated without errors.

## Known limits

### Android does not render under VMware

Verified on a VMware Workstation guest with 3D acceleration on. Everything up
to the display works: binder is set up, the container starts, the session
reports RUNNING and gets an IP. Then the window stays black and SystemUI
aborts with `drawRenderNode called on a context with no surface!`.

The cause is in Waydroid's Android image, not in this setup. Inside the
container:

```
I MESA    : Using gralloc0 CrOS API
W EGL-MAIN: failed to get driver name for fd -1
W EGL-MAIN: MESA-LOADER: failed to retrieve device information
```

Mesa sees `/dev/dri/renderD128`, which is present in the container and world
readable, and rejects it: the image's Mesa and minigbm are built for Intel and
AMD and carry no `vmwgfx` driver. There is also no `libEGL_swiftshader.so` in
the image's vendor EGL directory, so there is no software fallback to fall
back to.

Two things that look like fixes and are not:

- `ro.hardware.egl` / `ro.hardware.gralloc` in `waydroid_base.prop` are
  overwritten by Waydroid's own GPU probe at session start. The file said
  `swiftshader`; `getprop` inside the container returned `mesa`.
- `persist.waydroid.multi_windows=true` together with `waydroid show-full-ui`
  is its own bug: in multi-window mode there is no full-screen display
  surface, so SystemUI aborts with the same message for a different reason.

Android works on real hardware with Intel or AMD graphics, and in QEMU/KVM
with virgl. The installer says so when it detects a VMware guest rather than
setting properties that go nowhere.

### Everything else

- Wine will not run anti-cheat games, kernel-level drivers, or some DRM.
- Waydroid runs one Android instance. It keeps running in the background after
  you close an app and costs RAM and battery until stopped.
- Play Store apps that are ARM-only need the translation layer the installer
  adds; a few still misbehave.
- Quiet-mode and some Waydroid features behave differently per kernel.
- Tested on x86_64 Arch. Other bases are not supported by this script.
