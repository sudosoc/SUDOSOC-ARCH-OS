# Protection

## SUDOSOC Arsenal

A single window for every security tool on the system.

- A curated catalogue of ~97 tools across 10 categories, described in both
  English and Arabic — the window opens in English and the header button
  switches it, with the choice remembered
- Type three characters and the search reaches past the catalogue into **every
  enabled repository**, BlackArch included
- Install, update and remove without a terminal — a graphical password prompt
  feeds `sudo` directly and nothing is stored
- Package sources are resolved live from `pacman`, so an entry never breaks when
  a tool moves between the official repos, the AUR and BlackArch

BlackArch is wired up as a repository but none of its thousands of packages are
installed up front. The installer downloads `strap.sh`, computes its SHA-256,
scrapes the sum BlackArch publishes for that same file, and refuses to run the
script unless the two match.

An AUR package is a script written by anyone. Before one runs, Arsenal shows it
and marks the lines worth reading: downloads, `sudo`, a pipe into a shell, a
checksum that is skipped. Install stays off until you say you have read it.

## Looking at a file before opening it

Right click > Security > Inspect, or `sudosoc inspect <file>`. It says what the
file really is, whatever its name claims, gives its hashes, and pulls out the
addresses and commands written in it. It runs nothing and sends nothing.

## Hardening — two modes

A security workstation pulls in two directions. Day to day you want it shut:
nothing listening, profiles enforcing, kernel knobs tight. Working a target you
need the opposite — a listener to catch a reverse shell, forwarding for a pivot,
`ptrace` for a debugger, and no profile silently blocking a tool.

Rather than pick one and live with the wrong half, the system has both:

```
sudosoc-mode            show where things stand
sudosoc-mode locked     daily driver
sudosoc-mode lab        working a target
```

| | `locked` | `lab` |
|---|---|---|
| Firewall | all inbound rejected | inbound allowed from private ranges only |
| AppArmor | enforcing | complain — logs, never blocks (see below) |
| Tool services | stopped | started (`postgresql` by default) |
| auditd | base rules | base rules plus `ptrace` and `mount` |
| `ptrace_scope` | 1 | 0 |
| `ip_forward` | 0 | 1 |
| `rp_filter` | 1 | 0 — asymmetric routing for MITM work |
| `perf_event_paranoid` | 3 | 1 |

The lab zone opens `10/8`, `172.16/12`, `192.168/16` and `169.254/16` as
firewalld *sources*. firewalld matches a source before an interface, so lab
traffic lands in the permissive zone and anything arriving from a public
address still hits the rejecting one. Lab mode is not an open host.

`sudosoc-mode.service` re-applies the stored mode at boot, so a reboot never
quietly leaves you in the wrong posture.

A handful of profiles stay enforcing in lab mode, and that is fine. The files
under `/etc/apparmor.d/lxc/` are fragments meant to be pulled into another
profile rather than standalone ones, so `aa-complain` will not rewrite them.
What they confine is LXC containers — Waydroid — not anything started from a
shell, so leaving them alone costs nothing and forcing them into complain mode
would only weaken the Android container's isolation. The switch names them and
says so rather than reporting a clean sweep it did not make.

What the switch is allowed to touch lives in `/etc/sudosoc/mode.conf`.

### What is deliberately not hardened

`kernel.unprivileged_userns_clone` is left alone, and that is a decision rather
than an oversight. Chrome's sandbox, Flatpak, bubblewrap and Steam all need
unprivileged user namespaces. Locked mode is the mode you live in, so switching
that off would break everyday software while costing an attacker very little.
Set `HARDEN_USERNS=1` in `/etc/sudosoc/mode.conf` if you would rather have the
restriction and can do without those.

`execve` auditing is on in both modes — it is the record that makes an incident
reconstructable afterwards. To stop it filling the disk the installer caps the
audit log at 50 MB across 8 files and sets `max_log_file_action = ROTATE`.

### AppArmor needs a reboot

AppArmor does not come up on Arch unless the kernel is told to load it. The
installer appends

```
lsm=landlock,lockdown,yama,integrity,apparmor,bpf audit=1 audit_backlog_limit=8192
```

to GRUB or systemd-boot — backing the file up first, and skipping if the
parameter is already there — so AppArmor is inert until the next reboot. The
deprecated `apparmor=1 security=apparmor` pair is deliberately not used; it
interferes with `lsm=`.

Check it took with:

```
cat /sys/kernel/security/lsm
aa-status
```
