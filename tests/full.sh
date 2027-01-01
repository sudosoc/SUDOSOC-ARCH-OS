#!/usr/bin/env bash
#
# Installs the real thing on a clean Arch, in a container that boots systemd,
# then restarts it and looks again. Needs docker and about 25 GB for the
# largest group.
#
#   tests/full.sh desktop|windows|security|android
#
# What a container cannot show: the boot menu, the boot splash, the login
# screen on a real display, AppArmor, and Android itself.
set -euo pipefail
cd "$(dirname "$0")/.."
group="${1:-}"
case "$group" in
    desktop)  args="--desktop=kde --browser=firefox --only=base,hardware,desktop,everyday,branding,cursors,settings,recovery" ;;
    windows)  args="--only=base,windows,settings" ;;
    security) args="--only=base,security,hardening,settings" ;;
    android)  args="--android=vanilla --only=base,android,settings" ;;
    *) sed -n '3,12p' "$0" | sed 's/^# \{0,1\}//'; exit 2 ;;
esac
box="sudosoc-test-$group"
# These cannot pass in a container. Anything else that fails is a fault.
allowed='AppArmor is not in this kernel|AppArmor on the kernel line|auditd|Android image|AppArmor package'

docker build -q -t sudosoc-test - <<'D' >/dev/null
FROM archlinux:latest
RUN pacman -Syu --noconfirm --needed base sudo git curl base-devel systemd && useradd -m -G wheel tester \
 && echo 'tester ALL=(ALL) NOPASSWD: ALL' >/etc/sudoers.d/tester && systemctl mask systemd-firstboot.service
STOPSIGNAL SIGRTMIN+3
CMD ["/usr/lib/systemd/systemd"]
D
docker run -d --name "$box" --privileged --cgroupns=private --tmpfs /run --tmpfs /tmp:exec,size=6g sudosoc-test >/dev/null
as() { docker exec -u tester -w /home/tester/sudosoc -e TERM=dumb -e LANG=C.UTF-8 "$box" "$@"; }
settle() { for _ in $(seq 40); do docker exec "$box" systemctl is-system-running 2>/dev/null | grep -q 'running\|degraded' && return; sleep 2; done; }
settle
docker cp . "$box:/home/tester/sudosoc" >/dev/null
docker exec "$box" chown -R tester: /home/tester/sudosoc

bad=0
# shellcheck disable=SC2086
as ./install.sh $args --yes 2>&1 | sed 's/\x1b\[[0-9;]*m//g' | tee install.log | grep -E '^\[|^  \[|^ *!|^ *x ' || true
grep -q 'install finished' install.log || { echo "The installer stopped before the end:"; tail -40 install.log; exit 1; }
if grep -F '[--]' install.log | grep -vE "$allowed"; then echo "^ these should have passed"; bad=1; fi

echo "== installed"; as bash tests/inside.sh "$group" installed || bad=1
docker restart -t 60 "$box" >/dev/null; settle
echo "== after a restart"; as bash tests/inside.sh "$group" rebooted || bad=1
if [[ "$group" == security ]]; then echo "== doors in the firewall"; docker exec -u tester -w /home/tester/sudosoc -e TERM=dumb -e HOME=/home/tester -e USER=tester "$box" bash tests/day.sh doors || bad=1; fi
if [[ "$group" == desktop ]]; then
    for part in kinds paper vpn sharing helpers; do echo "== an ordinary day: $part"; docker exec -u tester -w /home/tester/sudosoc -e TERM=dumb -e LANG=C.UTF-8 -e HOME=/home/tester -e USER=tester "$box" timeout 900 bash tests/day.sh "$part" || bad=1; done
fi
if [[ "$group" == desktop ]] && compgen -G '/dev/dri/*' >/dev/null; then
    echo "== a real session"
    docker exec "$box" pacman -S --noconfirm --needed wayland plasma-wayland-protocols gcc spectacle >/dev/null
    docker exec "$box" chmod 666 /dev/udmabuf || true      # at the start systemd gave it to a group of its own
    as bash tests/session.sh /home/tester/pictures || bad=1
    docker cp "$box:/home/tester/pictures" . >/dev/null || true
fi
docker exec "$box" systemctl --failed --no-legend --plain || true
(( bad )) && echo "$group: something is wrong" || echo "$group: all good"
exit $bad
