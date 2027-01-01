# Protection

## Arsenal

97 security tools chosen by us, in ten groups and described in English and
Arabic, next to everything else that can be installed here. The search reaches
every repository, BlackArch included. How it works is in
[Programs, the menu and the dock](PROGRAMS.md).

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
sudosoc-mode lab --for 2h     the same, and locked again by itself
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

### Doors that open and shut with what they are for

| What you turn on | What opens, to private addresses only |
|---|---|
| The first shared folder | Samba, and the notice that lets Windows see the machine |
| Printers on the network | mDNS, by which they are found |
| Finding this machine from the phone | KDE Connect, and mDNS |

`sudosoc lan` says which are open. Turning the thing off shuts its door.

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

## What goes without the password

`/usr/lib/sudosoc/easy` is a list, and the only thing `/etc/sudoers.d/zz-sudosoc-easy`
lets the group wheel run without a password: a theme or a splash that is shipped, the
look of the login screen, the time zone, a snapshot, old package files, logs past
200 MB, crash records, locking, and starting again one of nine services. It takes
no path and no command from outside. Lab mode, packages, accounts, the firewall and
everything else still ask. Delete the sudoers file to be asked for all of it.

## What a program may reach

**Settings > Programs > Programs and permissions**, or `sudosoc-access`. A Flatpak is
held to its permissions by Flatpak itself. A program from pacman may do all that you
may; what you take from it is taken by starting it in a room (bubblewrap) where that
thing is not there. This holds when it is started from the menu, the dock or a file,
and not when its name is typed in a terminal. It keeps an honest program from what it
does not need; it is no cage for a hostile one.
