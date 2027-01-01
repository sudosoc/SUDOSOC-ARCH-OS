#!/usr/bin/env bash
#
# SUDOSOC ARCH OS - system hardening
#
# Two modes, switched with:  sudosoc-mode lab | locked
#
#   locked  - the daily driver. Inbound traffic rejected, AppArmor
#             enforcing, tool services stopped, kernel knobs tightened.
#   lab     - working on a target. Inbound allowed from private networks
#             so reverse shells and listeners work, AppArmor in complain
#             mode so profiles do not block tools, tool services up,
#             forwarding and ptrace open.
#
# Everything the mode touches is written through sudosoc-mode so that one
# command is the only thing that has to be right, and a boot-time unit
# re-applies whatever mode was last chosen.

SUDOSOC_HARDEN_PKGS=(firewalld apparmor audit openssh)

# Private ranges that count as "the lab" when lab mode is on. Traffic from
# anywhere else still hits the locked zone.
SUDOSOC_LAB_SOURCES=(10.0.0.0/8 172.16.0.0/12 192.168.0.0/16 169.254.0.0/16)

step_hardening() {
    step "System hardening"

    _harden_packages
    _harden_firewall
    _harden_apparmor
    _harden_audit
    _harden_sysctl_baseline
    _harden_ssh
    _harden_mode_tool
    _harden_kernel_cmdline
    _harden_apply_mode

    ok "Hardening installed - switch with: sudosoc-mode lab | locked"
}

# Configuring a posture is not the same as being in one. Without this the
# machine sits in no mode at all until the next reboot lets the boot unit
# run - the firewall set up but the kernel knobs untouched, which reads
# as "it did not work" and is fair enough.
_harden_apply_mode() {
    log "Putting the system into locked mode..."
    if [[ "${DRY_RUN:-0}" == "1" ]]; then
        printf '    %s$ sudo sudosoc-mode locked%s\n' "$C_DIM" "$C_RESET"
        return 0
    fi
    sudo /usr/local/bin/sudosoc-mode locked \
        || warn "Could not apply locked mode - run it by hand: sudosoc-mode locked"
}

# --------------------------------------------------------------------------
# packages
# --------------------------------------------------------------------------

_harden_packages() {
    log "Hardening packages..."
    pac_install "${SUDOSOC_HARDEN_PKGS[@]}"
}

# --------------------------------------------------------------------------
# firewalld
#
# Two zones. The interface lives in sudosoc-locked for good, so anything
# arriving from outside a private range is rejected whatever the mode.
# Switching to lab adds the private ranges as *sources* on sudosoc-lab;
# firewalld matches a source before an interface, so LAN traffic lands in
# the permissive zone and nothing else does.
# --------------------------------------------------------------------------

_harden_firewall() {
    log "Firewall zones..."

    if [[ "${DRY_RUN:-0}" == "1" ]]; then
        printf '    %s$ firewall-cmd --permanent --new-zone=sudosoc-locked%s\n' \
            "$C_DIM" "$C_RESET"
        printf '    %s$ firewall-cmd --permanent --new-zone=sudosoc-lab%s\n' \
            "$C_DIM" "$C_RESET"
        enable_service firewalld.service
        return 0
    fi

    enable_service firewalld.service
    run sudo systemctl start firewalld.service || {
        warn "firewalld would not start - skipping the zone setup."
        return 0
    }

    # Nothing below is allowed to abort the stage. A firewalld quirk must
    # not cost you AppArmor, auditd and sudosoc-mode; it warns and moves on.
    local z existing
    existing="$(sudo firewall-cmd --permanent --get-zones 2>/dev/null \
                || sudo firewall-cmd --get-zones 2>/dev/null || true)"

    for z in sudosoc-locked sudosoc-lab; do
        if printf '%s' "$existing" | tr ' ' '\n' | grep -qx "$z"; then
            log "Zone $z is already there."
        else
            run sudo firewall-cmd --permanent --new-zone="$z" \
                || warn "Could not create zone $z."
        fi
    done

    # REJECT rather than DROP: a refused connection is honest and makes
    # your own troubleshooting far quicker than a silent black hole.
    run sudo firewall-cmd --permanent --zone=sudosoc-locked --set-target=%%REJECT%% \
        || warn "Could not set the target on sudosoc-locked."
    run sudo firewall-cmd --permanent --zone=sudosoc-lab --set-target=ACCEPT \
        || warn "Could not set the target on sudosoc-lab."

    run sudo firewall-cmd --reload || warn "firewalld would not reload."

    # --set-default-zone is a stand-alone option: firewalld refuses it
    # alongside --permanent, and it is already persistent on its own.
    # It also needs the zone to exist, so it comes after the reload.
    run sudo firewall-cmd --set-default-zone=sudosoc-locked \
        || warn "Could not make sudosoc-locked the default zone."

    # Doors you had opened before there were zones.
    if have_cmd sudosoc-lan; then run sudo sudosoc-lan doors || true; fi

    ok "Zones sudosoc-locked and sudosoc-lab are in place."
}

# --------------------------------------------------------------------------
# AppArmor
# --------------------------------------------------------------------------

_harden_apparmor() {
    log "AppArmor..."
    enable_service apparmor.service
    # Starting it now is harmless either way: with the kernel parameter
    # missing the unit's ConditionSecurity fails and systemd records it as
    # skipped rather than broken.
    run sudo systemctl start apparmor.service >/dev/null 2>&1 || true
}

_apparmor_profiles() {
    # Only the profile files themselves - not abstractions/, tunables/,
    # local/ and the rest, which aa-enforce cannot take.
    find /etc/apparmor.d -maxdepth 1 -type f 2>/dev/null || true
}

# --------------------------------------------------------------------------
# auditd
#
# Rotation is set first: execve logging on a workstation is a lot of
# records, and an audit log that fills the disk is a worse outcome than
# one that rolls over.
# --------------------------------------------------------------------------

_harden_audit() {
    log "Audit rules..."

    if [[ -f /etc/audit/auditd.conf ]] && [[ "${DRY_RUN:-0}" != "1" ]]; then
        run sudo cp -n /etc/audit/auditd.conf /etc/audit/auditd.conf.sudosoc-backup
        run_sh "sudo sed -i \
            -e 's/^max_log_file *=.*/max_log_file = 50/' \
            -e 's/^num_logs *=.*/num_logs = 8/' \
            -e 's/^max_log_file_action *=.*/max_log_file_action = ROTATE/' \
            -e 's/^space_left_action *=.*/space_left_action = SYSLOG/' \
            -e 's/^disk_full_action *=.*/disk_full_action = ROTATE/' \
            /etc/audit/auditd.conf"
    fi

    write_root_file /etc/audit/rules.d/50-sudosoc-base.rules <<'EOF'
## SUDOSOC ARCH OS - base audit rules.
## Written by the installer. Mode-specific rules live in 60-sudosoc-mode.rules.

-D
-b 8192
-f 1
--backlog_wait_time 60000

## Accounts and privilege
-w /etc/passwd     -p wa -k identity
-w /etc/group      -p wa -k identity
-w /etc/shadow     -p wa -k identity
-w /etc/gshadow    -p wa -k identity
-w /etc/sudoers    -p wa -k identity
-w /etc/sudoers.d/ -p wa -k identity

## Logins
-w /var/log/lastlog -p wa -k logins
-w /var/run/faillock -p wa -k logins

## Kernel modules
-a always,exit -F arch=b64 -S init_module,finit_module,delete_module -k modules
-w /usr/bin/kmod -p x -k modules

## Changing who you are
-a always,exit -F arch=b64 -S setuid,setgid,setreuid,setregid -F auid>=1000 -F auid!=unset -k privchange

## Clock
-a always,exit -F arch=b64 -S adjtimex,settimeofday,clock_settime -k time-change
-w /etc/localtime -p wa -k time-change

## Scheduled work and services
-w /etc/systemd/ -p wa -k services
-w /etc/cron.d/  -p wa -k services

## Every command run by a real user - the record that makes an incident
## reconstructable after the fact.
-a always,exit -F arch=b64 -S execve -F auid>=1000 -F auid!=unset -k exec
-a always,exit -F arch=b32 -S execve -F auid>=1000 -F auid!=unset -k exec
EOF

    enable_service auditd.service
    # auditd does not need the audit=1 kernel parameter to run - that only
    # buys auditing before the daemon is up - so start it now rather than
    # leaving the system unaudited until the next reboot.
    run sudo systemctl start auditd.service \
        || warn "auditd would not start - check: systemctl status auditd"
    ok "Audit rules written (login, privilege, modules, every command)."
}

# --------------------------------------------------------------------------
# sysctl - the part that is true in both modes
# --------------------------------------------------------------------------

_harden_sysctl_baseline() {
    log "Kernel settings..."

    write_root_file /etc/sysctl.d/90-sudosoc-baseline.conf <<'EOF'
# SUDOSOC ARCH OS - always on, in either mode.
# Mode-dependent knobs are written by sudosoc-mode into 95-sudosoc-mode.conf.

# Network
net.ipv4.tcp_syncookies = 1
net.ipv4.conf.all.accept_source_route = 0
net.ipv4.conf.default.accept_source_route = 0
net.ipv6.conf.all.accept_source_route = 0
net.ipv4.conf.all.accept_redirects = 0
net.ipv4.conf.default.accept_redirects = 0
net.ipv6.conf.all.accept_redirects = 0
net.ipv4.conf.all.secure_redirects = 0
net.ipv4.conf.all.send_redirects = 0
net.ipv4.conf.default.send_redirects = 0
net.ipv4.icmp_echo_ignore_broadcasts = 1
net.ipv4.icmp_ignore_bogus_error_responses = 1
net.ipv4.conf.all.log_martians = 1

# Filesystem - stops the classic symlink and hardlink races in /tmp
fs.protected_hardlinks = 1
fs.protected_symlinks = 1
fs.protected_fifos = 2
fs.protected_regular = 2

# Kernel
kernel.dmesg_restrict = 1
kernel.kexec_load_disabled = 1
EOF

    run sudo sysctl --system >/dev/null 2>&1 || true
}

# --------------------------------------------------------------------------
# SSH - installed, hardened, and left switched off
# --------------------------------------------------------------------------

_harden_ssh() {
    log "SSH (installed, not running)..."

    write_root_file /etc/ssh/sshd_config.d/99-sudosoc.conf <<'EOF'
# SUDOSOC ARCH OS - applies whenever you start sshd by hand.
# The service is NOT enabled: start it with  sudo systemctl start sshd

PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
PubkeyAuthentication yes
PermitEmptyPasswords no
MaxAuthTries 3
LoginGraceTime 20
X11Forwarding no
ClientAliveInterval 300
ClientAliveCountMax 2

# Left on deliberately: pivoting through this host needs it.
AllowTcpForwarding yes
EOF

    run sudo systemctl disable sshd.service >/dev/null 2>&1 || true
    warn "sshd accepts keys only - add one before you ever start it."
}

# --------------------------------------------------------------------------
# the mode tool
# --------------------------------------------------------------------------

_harden_mode_tool() {
    log "Installing sudosoc-mode..."

    # Yours to edit, so a later run leaves it alone.
    [[ -e /etc/sudosoc/mode.conf ]] || write_root_file /etc/sudosoc/mode.conf <<'EOF'
# SUDOSOC ARCH OS - what the mode switch is allowed to touch.
# Edit, then run:  sudosoc-mode apply

# Services started in lab mode and stopped in locked mode. Only ones that
# are actually installed are touched.
LAB_SERVICES="postgresql"

# Unprivileged user namespaces.
#
# Left alone by default, and that is deliberate. Chrome's sandbox,
# Flatpak, bubblewrap and Steam all need them, and locked mode is the
# mode you live in - tightening this would break daily software rather
# than attack tooling. Set to 1 if you would rather have the restriction
# and can live without those.
HARDEN_USERNS=0
EOF

    write_root_file /usr/local/bin/sudosoc-mode <<'SUDOSOC_MODE_EOF'
#!/usr/bin/env bash
#
# sudosoc-mode - switch SUDOSOC ARCH OS between its two postures.
#
#   sudosoc-mode            show where things stand
#   sudosoc-mode lab        open up for work against a target
#   sudosoc-mode lab --for 2h     the same, and back to locked by itself
#   sudosoc-mode locked     daily driver
#   sudosoc-mode apply      re-apply whatever is stored (used at boot)
#
set -uo pipefail

STATE=/var/lib/sudosoc/mode
UNTIL=/var/lib/sudosoc/mode-until       # when lab ends by itself, in seconds since 1970
CONF=/etc/sudosoc/mode.conf
LAB_SOURCES=(10.0.0.0/8 172.16.0.0/12 192.168.0.0/16 169.254.0.0/16)

LAB_SERVICES="postgresql"
HARDEN_USERNS=0
# shellcheck disable=SC1090
[[ -r "$CONF" ]] && source "$CONF"

G=$'\033[0;32m'; A=$'\033[0;33m'; R=$'\033[0;31m'; D=$'\033[2m'; N=$'\033[0m'

say()  { printf '%s\n' "$*"; }
good() { printf '  %s[ok]%s %s\n' "$G" "$N" "$*"; }
note() { printf '  %s[--]%s %s\n' "$D" "$N" "$*"; }
bad()  { printf '  %s[!]%s  %s\n' "$A" "$N" "$*" >&2; }

need_root() {
    [[ $EUID -eq 0 ]] && return 0
    exec sudo -E "$0" "$@"
}

have() { command -v "$1" >/dev/null 2>&1; }

# ---------------------------------------------------------------- firewall

apply_firewall() {
    have firewall-cmd || { note "firewalld not installed - firewall unchanged."; return 0; }
    systemctl is-active --quiet firewalld 2>/dev/null || {
        bad "firewalld is not running - firewall unchanged."
        return 0
    }

    local s
    if [[ "$1" == "lab" ]]; then
        for s in "${LAB_SOURCES[@]}"; do
            firewall-cmd --permanent --zone=sudosoc-lab --add-source="$s" \
                >/dev/null 2>&1
        done
        firewall-cmd --reload >/dev/null 2>&1
        good "Firewall: inbound allowed from private networks."
    else
        for s in "${LAB_SOURCES[@]}"; do
            firewall-cmd --permanent --zone=sudosoc-lab --remove-source="$s" \
                >/dev/null 2>&1
        done
        firewall-cmd --reload >/dev/null 2>&1
        good "Firewall: all inbound rejected."
    fi
}

# ---------------------------------------------------------------- apparmor

apply_apparmor() {
    have aa-status || { note "AppArmor tools missing - profiles unchanged."; return 0; }
    grep -qw apparmor /sys/kernel/security/lsm 2>/dev/null || {
        note "AppArmor is not in this kernel's LSM list - reboot, then: sudosoc-mode apply"
        return 0
    }

    # Profiles are not all at the top level - some ship in subdirectories -
    # so this walks the tree and excludes the directories that hold things
    # which are not profiles. A -maxdepth 1 listing silently leaves the
    # nested ones enforcing, which in lab mode is the one outcome that
    # must not happen: a profile you did not know about blocking a tool.
    local profiles=()
    mapfile -t profiles < <(find /etc/apparmor.d -type f \
        -not -path '*/abstractions/*' \
        -not -path '*/tunables/*' \
        -not -path '*/local/*' \
        -not -path '*/disable/*' \
        -not -path '*/force-complain/*' \
        -not -path '*/cache*' \
        -not -path '*/abi/*' \
        -not -name 'README*' \
        -not -name '*.md' \
        2>/dev/null)
    [[ ${#profiles[@]} -eq 0 ]] && { note "No AppArmor profiles to switch."; return 0; }

    local tool=aa-enforce
    [[ "$1" == "lab" ]] && tool=aa-complain

    # aa-complain and aa-enforce give up on the whole invocation as soon as
    # one argument is not a profile they can parse, so handing them the
    # entire tree means a single odd file silently leaves every profile
    # where it was. Chunks limit the blast radius, and a chunk that fails
    # is retried one file at a time so only the genuinely bad file is lost.
    local -i i chunk=25
    local -a batch=() rejects=()
    for (( i = 0; i < ${#profiles[@]}; i += chunk )); do
        batch=("${profiles[@]:i:chunk}")
        "$tool" "${batch[@]}" >/dev/null 2>&1 && continue
        local p
        for p in "${batch[@]}"; do
            "$tool" "$p" >/dev/null 2>&1 || rejects+=("$p")
        done
    done

    if (( ${#rejects[@]} )); then
        note "${#rejects[@]} files were not profiles AppArmor would take, e.g. ${rejects[0]}"
    fi

    # Report what the kernel actually holds, not how many files were
    # handed to the tool - the two differ, and the file count is the one
    # that cannot tell you whether the switch worked.
    local enf com
    enf="$(aa-status --enforced 2>/dev/null)"
    com="$(aa-status --complaining 2>/dev/null)"
    if [[ "$1" != "lab" ]]; then
        good "AppArmor: $enf enforcing, $com complaining."
    elif [[ "${enf:-0}" -eq 0 ]]; then
        good "AppArmor: all $com profiles complaining - logs, does not block."
    elif (( ${#rejects[@]} )); then
        # Known reason, and usually a harmless one: the files above are
        # profile fragments meant to be pulled into another profile, so
        # the tools will not rewrite them. On Arch these are the LXC
        # container profiles, which confine containers - Waydroid - and
        # not anything you start from a shell.
        good "AppArmor: $com complaining."
        note "$enf stay enforcing - from the files above, which the tools cannot rewrite."
        note "Those confine containers, not your shell. If a tool does misbehave: aa-status"
    else
        bad "AppArmor: $com complaining, but $enf still enforcing for no clear reason."
        bad "Those can still block a tool. See which: aa-status"
    fi
}

# ---------------------------------------------------------------- services

apply_services() {
    local svc started=0 stopped=0
    for svc in $LAB_SERVICES; do
        systemctl list-unit-files "${svc}.service" >/dev/null 2>&1 || continue
        systemctl cat "${svc}.service" >/dev/null 2>&1 || continue
        if [[ "$1" == "lab" ]]; then
            systemctl start "${svc}.service" >/dev/null 2>&1 && started=$((started+1))
        else
            systemctl stop "${svc}.service" >/dev/null 2>&1 && stopped=$((stopped+1))
        fi
    done
    if [[ "$1" == "lab" ]]; then
        good "Tool services: $started started."
    else
        good "Tool services: $stopped stopped."
    fi
}

# ------------------------------------------------------------------ sysctl

sysctl_exists() { [[ -e "/proc/sys/${1//.//}" ]]; }

apply_sysctl() {
    local mode="$1" f=/etc/sysctl.d/95-sudosoc-mode.conf
    local -a pairs=()

    if [[ "$mode" == "lab" ]]; then
        pairs=(
            kernel.yama.ptrace_scope=0
            net.ipv4.ip_forward=1
            net.ipv4.conf.all.rp_filter=0
            net.ipv4.conf.default.rp_filter=0
            kernel.perf_event_paranoid=1
            kernel.kptr_restrict=1
        )
        [[ "$HARDEN_USERNS" == "1" ]] && pairs+=(kernel.unprivileged_userns_clone=1)
    else
        pairs=(
            kernel.yama.ptrace_scope=1
            net.ipv4.ip_forward=0
            net.ipv4.conf.all.rp_filter=1
            net.ipv4.conf.default.rp_filter=1
            kernel.perf_event_paranoid=3
            kernel.kptr_restrict=2
        )
        [[ "$HARDEN_USERNS" == "1" ]] && pairs+=(kernel.unprivileged_userns_clone=0)
    fi

    # Only write knobs this kernel actually has, so a kernel without one
    # of them does not turn every later sysctl run into an error.
    {
        echo "# Written by sudosoc-mode - rewritten on every switch, do not edit."
        echo "# mode: $mode"
        local p k
        for p in "${pairs[@]}"; do
            k="${p%%=*}"
            sysctl_exists "$k" && echo "$p"
        done
    } >"$f"

    sysctl -p "$f" >/dev/null 2>&1
    good "Kernel knobs: $mode values applied."
}

# ------------------------------------------------------------------- audit

apply_audit() {
    local f=/etc/audit/rules.d/60-sudosoc-mode.rules
    have auditctl || { note "auditd not installed - rules unchanged."; return 0; }

    if [[ "$1" == "lab" ]]; then
        cat >"$f" <<'EOF'
## lab mode - extra detail while working on a target.
-a always,exit -F arch=b64 -S ptrace -k ptrace
-a always,exit -F arch=b64 -S mount,umount2 -k mount
EOF
    else
        cat >"$f" <<'EOF'
## locked mode - the base rules are enough.
EOF
    fi

    if have augenrules; then
        augenrules --load >/dev/null 2>&1 \
            && good "Audit rules reloaded." \
            || bad "Audit rules written but would not load - check: auditctl -l"
    else
        note "augenrules missing - rules take effect after a reboot."
    fi
}

# -------------------------------------------------------------------- main

# Lab left open by accident is the likeliest way for this to go wrong, so it
# can be given an end. A systemd timer keeps it, and the boot unit looks at the
# stored time, so a restart does not make it last longer.
plan_end() {
    local s="$1"
    systemctl stop sudosoc-mode-back.timer >/dev/null 2>&1
    rm -f "$UNTIL"
    (( s > 0 )) || return 0
    echo $(( $(date +%s) + s )) >"$UNTIL"
    if systemd-run --quiet --collect --unit=sudosoc-mode-back --on-active="$s" --timer-property=AccuracySec=5 "$SELF" locked; then
        good "Back to locked at $(date -d "+$s seconds" +%H:%M)."
    else
        rm -f "$UNTIL"
        bad "The timer could not be set, so lab stays on until you switch back."
    fi
}

seconds_in() {          # 90m, 2h, 1h30m; a bare number is minutes
    local t="$1" h=0 m=0
    if [[ "$t" =~ ^[0-9]{1,4}$ ]]; then m="$t"
    elif [[ "$t" =~ ^(([0-9]{1,2})h)?(([0-9]{1,4})m)?$ && -n "$t" ]]; then h="${BASH_REMATCH[2]:-0}" m="${BASH_REMATCH[4]:-0}"
    else return 1; fi
    echo $(( 10#$h * 3600 + 10#$m * 60 ))
}

SELF=/usr/local/bin/sudosoc-mode

set_mode() {
    local mode="$1" ends="${2:-0}"
    install -d -m 755 "$(dirname "$STATE")"
    [[ "$(cat "$STATE" 2>/dev/null)" == "$mode" ]] || logger -t sudosoc-mode "Switched to $mode" || true      # for Protection > History
    echo "$mode" >"$STATE"

    say ""
    say "Switching to ${mode} mode"
    say ""
    apply_firewall  "$mode"
    apply_apparmor  "$mode"
    apply_services  "$mode"
    apply_sysctl    "$mode"
    apply_audit     "$mode"
    say ""
    plan_end "$ends"
    if [[ "$mode" == "lab" && "$ends" == 0 ]]; then
        printf '  %sInbound is open to private networks. Switch back when you are done:%s\n' "$A" "$N"
        printf '  %ssudosoc-mode locked%s\n\n' "$A" "$N"
    fi
}

# Showing the status must never pop a password box. Anything needing root
# goes through priv(), which uses sudo non-interactively and simply fails
# if there is no cached timestamp - the line then says so instead of
# asking. PRIV_OK records whether that worked, so the footer can tell you
# the difference between "nothing to report" and "not allowed to look".
PRIV_OK=1

priv() {
    if [[ $EUID -eq 0 ]]; then
        "$@" 2>/dev/null
    elif sudo -n true 2>/dev/null; then
        sudo -n "$@" 2>/dev/null
    else
        PRIV_OK=0
        return 1
    fi
}

show_status() {
    local mode="locked"
    [[ -r "$STATE" ]] && mode="$(cat "$STATE")"

    say ""
    printf '  SUDOSOC mode: %s%s%s\n' "$G" "$mode" "$N"
    [[ "$mode" == "lab" && -r "$UNTIL" ]] && printf '  until %s\n' "$(date -d "@$(cat "$UNTIL")" +%H:%M)"
    say ""

    local zone src
    if ! have firewall-cmd || ! systemctl is-active --quiet firewalld 2>/dev/null; then
        printf '  firewall   %snot running%s\n' "$R" "$N"
    elif zone="$(priv firewall-cmd --get-default-zone)" && [[ -n "$zone" ]]; then
        printf '  firewall   %s\n' "$zone"
        src="$(priv firewall-cmd --zone=sudosoc-lab --list-sources)"
        printf '  lab zone   %s\n' "${src:-(no sources - inbound rejected)}"
    else
        printf '  firewall   running (need root to read the zones)\n'
    fi

    # /sys/kernel/security/lsm is world readable, so whether AppArmor is
    # live in this kernel can be answered without asking for anything.
    local enf com
    if ! have aa-status; then
        printf '  apparmor   %snot installed%s\n' "$A" "$N"
    elif ! grep -qw apparmor /sys/kernel/security/lsm 2>/dev/null; then
        printf '  apparmor   %snot active in this kernel - reboot after the install%s\n' "$A" "$N"
    elif enf="$(priv aa-status --enforced)" && [[ -n "$enf" ]]; then
        com="$(priv aa-status --complaining)"
        printf '  apparmor   active: %s enforcing, %s complaining\n' "$enf" "${com:-?}"
    else
        printf '  apparmor   active (need root for the profile counts)\n'
    fi

    local rules
    if ! systemctl is-active --quiet auditd 2>/dev/null; then
        printf '  auditd     %snot running%s\n' "$A" "$N"
    elif rules="$(priv auditctl -l)"; then
        printf '  auditd     running, %s rules\n' "$(printf '%s\n' "$rules" | grep -c .)"
    else
        printf '  auditd     running (need root to count the rules)\n'
    fi

    printf '  ptrace     %s\n' "$(sysctl -n kernel.yama.ptrace_scope 2>/dev/null || echo '?')"
    printf '  forwarding %s\n' "$(sysctl -n net.ipv4.ip_forward 2>/dev/null || echo '?')"
    printf '  sshd       %s\n' "$(systemctl is-active sshd 2>/dev/null || true)"

    if [[ "$PRIV_OK" == "0" ]]; then
        printf '\n  %sSome lines need root: sudo sudosoc-mode%s\n' "$D" "$N"
    fi
    say ""
}

# key=value for anything that wants to read this rather than look at it.
# Parsing the human table means guessing at column padding, and a label
# that happens to be one character longer silently drops a row.
porcelain() {
    local mode="locked"
    [[ -r "$STATE" ]] && mode="$(cat "$STATE")"
    echo "mode=$mode"
    [[ "$mode" == "lab" && -r "$UNTIL" ]] && echo "until=$(cat "$UNTIL")"

    if have firewall-cmd && systemctl is-active --quiet firewalld 2>/dev/null; then
        echo "firewall=$(priv firewall-cmd --get-default-zone || echo unknown)"
        echo "lab_sources=$(priv firewall-cmd --zone=sudosoc-lab --list-sources || echo '')"
    else
        echo "firewall="
        echo "lab_sources="
    fi

    if have aa-status && grep -qw apparmor /sys/kernel/security/lsm 2>/dev/null; then
        echo "apparmor=active"
        echo "apparmor_enforced=$(priv aa-status --enforced || echo '')"
        echo "apparmor_complaining=$(priv aa-status --complaining || echo '')"
    else
        echo "apparmor=inactive"
        echo "apparmor_enforced="
        echo "apparmor_complaining="
    fi

    if systemctl is-active --quiet auditd 2>/dev/null; then
        echo "auditd=running"
        echo "audit_rules=$(priv auditctl -l | grep -c . || echo '')"
    else
        echo "auditd=stopped"
        echo "audit_rules="
    fi

    echo "ptrace_scope=$(sysctl -n kernel.yama.ptrace_scope 2>/dev/null || echo '')"
    echo "ip_forward=$(sysctl -n net.ipv4.ip_forward 2>/dev/null || echo '')"
    echo "sshd=$(systemctl is-active sshd 2>/dev/null || true)"
    echo "privileged=$PRIV_OK"
}

case "${1:-status}" in
    --porcelain|porcelain) porcelain ;;
    lab)
        need_root "$@"
        ends=0
        if [[ "${2:-}" == "--for" ]]; then
            ends="$(seconds_in "${3:-}")" && (( ends >= 60 && ends <= 604800 )) \
                || { echo "For how long? For example: sudosoc-mode lab --for 2h" >&2; exit 2; }
        elif [[ -n "${2:-}" ]]; then echo "Unknown: $2  (try: sudosoc-mode --help)" >&2; exit 2; fi
        set_mode lab "$ends" ;;
    locked)   need_root "$@"; set_mode locked ;;
    apply)
        need_root "$@"
        m="locked"; [[ -r "$STATE" ]] && m="$(cat "$STATE")"
        left=0
        if [[ "$m" == "lab" && -r "$UNTIL" ]]; then
            left=$(( $(cat "$UNTIL") - $(date +%s) ))
            (( left > 0 )) || { m=locked; left=0; }
        fi
        set_mode "$m" "$left" ;;
    status) [[ "${2:-}" == "--porcelain" ]] && porcelain || show_status ;;
    "")     show_status ;;
    -h|--help)
        cat <<'EOF'
sudosoc-mode - switch SUDOSOC ARCH OS between two postures

  sudosoc-mode            show where things stand
  sudosoc-mode locked     daily driver: inbound rejected, AppArmor
                          enforcing, tool services down, kernel tight
  sudosoc-mode lab        working a target: inbound open from private
                          networks, AppArmor complaining, tool services
                          up, forwarding and ptrace available
  sudosoc-mode lab --for 2h
                          the same, back to locked by itself after that
  sudosoc-mode apply      re-apply the stored mode
  sudosoc-mode --porcelain
                          the same state as key=value, for scripts

What it changes is listed in /etc/sudosoc/mode.conf
EOF
        ;;
    *) echo "Unknown: $1  (try: sudosoc-mode --help)" >&2; exit 2 ;;
esac
SUDOSOC_MODE_EOF

    run sudo chmod 755 /usr/local/bin/sudosoc-mode

    # Re-apply the stored mode at boot, so a reboot never silently lands
    # you in the wrong posture.
    write_root_file /etc/systemd/system/sudosoc-mode.service <<'EOF'
[Unit]
Description=Apply the stored SUDOSOC mode
After=firewalld.service auditd.service apparmor.service
Wants=firewalld.service

[Service]
Type=oneshot
ExecStart=/usr/local/bin/sudosoc-mode apply
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
EOF

    run sudo systemctl daemon-reload || true
    enable_service sudosoc-mode.service
}

# --------------------------------------------------------------------------
# kernel command line - AppArmor needs an lsm= parameter to come up at all
# --------------------------------------------------------------------------

SUDOSOC_LSM="lsm=landlock,lockdown,yama,integrity,apparmor,bpf"
SUDOSOC_AUDIT_CMDLINE="audit=1 audit_backlog_limit=8192"

_harden_kernel_cmdline() {
    log "Kernel command line (AppArmor + audit)..."
    kernel_cmdline_add "$SUDOSOC_LSM $SUDOSOC_AUDIT_CMDLINE" "apparmor" || true
}
