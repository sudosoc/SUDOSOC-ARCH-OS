#!/usr/bin/env bash
# An ordinary day on an installed system. Runs inside the machine tests/full.sh
# made, as the ordinary user, once it has been restarted.
#
#   day.sh kinds           makes a real file of each kind: the right program is
#                          behind each, and those that can read without a
#                          screen do
#   day.sh paper           prints to a pretend printer and looks at the page
#   day.sh vpn             an OpenVPN and a WireGuard file go in, on, off, out
#   day.sh sharing         a folder is shared, read, written to and shut again
#   day.sh doors           what sharing does to the firewall (security group)
#   day.sh open <pictures> opens files the way a double click does (needs a
#                          session; tests/session.sh calls this)
set -uo pipefail
# The kind of a file is asked the way Plasma does.
export XDG_CURRENT_DESKTOP=KDE KDE_SESSION_VERSION=6 KDE_FULL_SESSION=true QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-offscreen}"
bad=0; d=/tmp/day; mkdir -p "$d"; cd "$d" || exit 1
say() { if (( $1 )); then echo "  [x]  $2"; bad=1; else echo "  [ok] $2"; fi; }

make_files() {
    [[ -e done ]] && return
    printf 'An ordinary day.\n' >note.txt; printf '# Title\n' >read.md; printf '{"a": 1}\n' >data.json
    printf 'item,price\nbread,5\n' >sheet.csv; printf '<!doctype html><title>x</title><p>x\n' >page.html
    printf '<svg xmlns="http://www.w3.org/2000/svg" width="90" height="90"><circle cx="45" cy="45" r="40"/></svg>\n' >drawing.svg
    printf 'From: a@example.org\nTo: b@example.org\nSubject: Hello\nDate: Thu, 31 Dec 2026 10:00:00 +0000\n\nHello\n' >letter.eml
    printf 'BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:x\r\nBEGIN:VEVENT\r\nUID:1\r\nDTSTAMP:20261231T100000Z\r\nDTSTART:20261231T100000Z\r\nSUMMARY:x\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n' >day.ics
    python3 -c 'from PIL import Image, ImageDraw
i = Image.new("RGB", (900, 600), (20, 40, 80)); ImageDraw.Draw(i).rectangle((200, 150, 700, 450), fill=(160, 20, 30))
for f in ("photo.jpg", "picture.png", "small.gif", "web.webp"): i.save(f)'
    ffmpeg -v error -y -f lavfi -i testsrc=s=640x360:d=20 -f lavfi -i sine=d=20 -c:v libx264 -pix_fmt yuv420p -c:a aac clip.mp4
    ffmpeg -v error -y -i clip.mp4 -c copy clip.mkv; ffmpeg -v error -y -i clip.mp4 -c:v libvpx-vp9 -deadline realtime -c:a libopus -t 3 clip.webm
    for f in mp3 flac ogg wav; do ffmpeg -v error -y -f lavfi -i sine=d=20 "song.$f"; done
    for f in docx odt rtf pdf; do soffice --headless --convert-to "$f" note.txt >/dev/null 2>&1; done
    for f in xlsx ods; do soffice --headless --convert-to "$f" sheet.csv >/dev/null 2>&1; done
    soffice --headless --convert-to odp drawing.svg >/dev/null 2>&1 || true
    soffice --headless --infilter=impress_svg_Import --convert-to pptx drawing.svg >/dev/null 2>&1 || true
    python3 -c 'import zipfile, tarfile
z = zipfile.ZipFile("box.zip", "w"); z.write("note.txt"); z.close(); t = tarfile.open("box.tar.gz", "w:gz"); t.add("note.txt"); t.close()'
    printf 'a-password\na-password\n' | keepassxc-cli db-create -q -p keys.kdbx >/dev/null 2>&1
    touch done
}

case "${1:-}" in
kinds)
    make_files
    while read -r f want; do
        [[ -s "$f" ]]; say $? "$f was made" >made; grep -q '\[x\]' made && { cat made; bad=1; continue; }
        kind="$(xdg-mime query filetype "$f")"; got="$(xdg-mime query default "$kind")"
        grep -qiE "$want" <<<"$got"; say $? "$f ($kind) opens in ${got%.desktop}"
    done <<'L'
note.txt kate
read.md kate|marknote
data.json kate
page.html firefox
sheet.csv calc
sheet.xlsx calc
sheet.ods calc
note.docx writer
note.odt writer
note.rtf writer
note.pdf okular
photo.jpg gwenview
picture.png gwenview
small.gif gwenview
web.webp gwenview
drawing.svg gwenview
clip.mp4 haruna
clip.mkv haruna
clip.webm haruna
song.mp3 strawberry
song.flac strawberry
song.ogg strawberry
song.wav strawberry
box.zip ark
box.tar.gz ark
letter.eml thunderbird
day.ics thunderbird
keys.kdbx keepassxc
L
    sudosoc-filetypes check; say $? "No common kind is without a program"
    # Your own choice wins over ours.
    mkdir -p ~/.config; kept="$(cat ~/.config/mimeapps.list 2>/dev/null)"
    xdg-mime default org.kde.okular.desktop image/png; [[ "$(xdg-mime query default image/png)" == org.kde.okular.desktop ]]; say $? "Your own choice wins"
    if [[ -n "$kept" ]]; then printf '%s\n' "$kept" >~/.config/mimeapps.list; else rm -f ~/.config/mimeapps.list; fi
    soffice --headless --convert-to pdf --outdir back note.docx >/dev/null 2>&1; pdftotext back/note.pdf - | grep -q "ordinary day"; say $? "A Word file is read"
    bsdtar -tf box.zip | grep -q note.txt; say $? "An archive is looked into" ;;
paper)
    make_files; mkdir -p tray; rm -f tray/*
    systemctl is-enabled cups.socket >/dev/null; say $? "Printing waits for work"
    ippeveprinter -n localhost -f application/pdf,image/pwg-raster,image/urf -k -d "$d/tray" -p 8631 -r off "Pretend" >printer.log 2>&1 & pr=$!
    sleep 3
    sudo lpadmin -p Pretend -E -v ipp://localhost:8631/ipp/print -m everywhere 2>add.log; say $? "A printer without a driver is added"; cat add.log
    lp -d Pretend note.pdf >/dev/null; say $? "A page is sent"
    for _ in $(seq 40); do compgen -G 'tray/*' >/dev/null && [[ -z "$(lpstat -o Pretend 2>/dev/null)" ]] && break; sleep 1; done
    compgen -G 'tray/*' >/dev/null; say $? "It comes out: $(ls tray | head -1)"
    sudo lpadmin -x Pretend; kill $pr
    (( bad )) && { tail -5 printer.log; sudo tail -15 /var/log/cups/error_log; } ;;
vpn)
    nmcli -t general status >/dev/null || { echo "  [x]  NetworkManager does not run"; exit 1; }
    openssl req -x509 -newkey rsa:2048 -nodes -keyout k.pem -out c.pem -days 2 -subj /CN=test 2>/dev/null
    { printf 'client\ndev tun\nproto udp\nremote 192.0.2.10 1194\nnobind\n'; for x in ca cert; do echo "<$x>"; cat c.pem; echo "</$x>"; done; echo '<key>'; cat k.pem; echo '</key>'; } >work.ovpn
    printf '[Interface]\nPrivateKey = %s\nAddress = 10.99.0.2/32\n[Peer]\nPublicKey = %s\nAllowedIPs = 10.99.0.0/24\nEndpoint = 192.0.2.11:51820\n' "$(wg genkey)" "$(wg genkey | wg pubkey)" >a-long-name-for-a-lab.conf
    printf 'client\nremote 192.0.2.1\nca nowhere.crt\n' >lost.ovpn
    kind="$(xdg-mime query filetype work.ovpn)"; [[ "$(xdg-mime query default "$kind")" == sudosoc-vpn.desktop ]]; say $? "A double click on an .ovpn file asks to add it"
    sudo sudosoc-vpn add work.ovpn; say $? "The OpenVPN file goes in"
    sudo sudosoc-vpn add a-long-name-for-a-lab.conf; say $? "The WireGuard file goes in, long name and all"
    ! sudo sudosoc-vpn add lost.ovpn 2>why; say $? "One that lacks a part is refused"; grep -q nowhere.crt why; say $? "and says which part"
    ! sudo sudosoc-vpn add note.txt 2>/dev/null; say $? "A text file is refused"
    ! sudo sudosoc-vpn | grep -q '^  on'; say $? "None is on by itself"
    wg_="$(sudo sudosoc-vpn | awk '/WireGuard/{print $3}')"
    sudo sudosoc-vpn on "$wg_" && ip -br address show "$wg_" | grep -q 10.99.0.2; say $? "It is switched on"
    sudo sudosoc-vpn off "$wg_" && ! ip link show "$wg_" >/dev/null 2>&1; say $? "And off"
    sudo sudosoc-vpn remove "$wg_" && sudo sudosoc-vpn remove work; say $? "Both are removed" ;;
sharing)
    mkdir -p "$HOME/For others"; echo "from this side" >"$HOME/For others/a.txt"; echo "from there" >b.txt
    ! systemctl -q is-active smb.service; say $? "Nothing is shared at first"
    sudosoc-lan share "$HOME/For others"; say $? "A folder is shared"
    printf 'a-long-password\n' | sudo sudosoc-lan password; say $? "It gets a password"
    systemctl -q is-active smb.service; say $? "The service runs"
    c() { smbclient "//127.0.0.1/For others" -U "$USER%$1" -c "$2" 2>&1; }
    for _ in 1 2 3 4 5; do c a-long-password ls >/dev/null && break; sleep 1; done
    c a-long-password "get a.txt got.txt" >smb.log && grep -q "from this side" got.txt; say $? "Others read it"
    ! c wrong ls >/dev/null; say $? "Not without the password"
    ! smbclient -N "//127.0.0.1/For others" -c ls >/dev/null 2>&1; say $? "Nor as a guest"
    c a-long-password "put b.txt" >/dev/null; [[ ! -e "$HOME/For others/b.txt" ]]; say $? "Nobody writes there"
    sudosoc-lan share "$HOME/For others" --write && sleep 2 && c a-long-password "put b.txt" >>smb.log; grep -q "from there" "$HOME/For others/b.txt"; say $? "Until you allow it"
    [[ "$(stat -c %U "$HOME/For others/b.txt")" == "$USER" ]]; say $? "What they bring is yours"
    ! sudo sudosoc-lan share /etc 2>/dev/null; say $? "A folder of the system is refused"
    sudosoc-lan unshare "For others" && ! systemctl -q is-active smb.service && ! systemctl -q is-enabled smb.service; say $? "Unsharing the last one shuts it all"
    (( bad )) && { cat smb.log; sudo testparm -s 2>&1 | tail -30; } ;;
doors)
    # On a machine with the firewall and both modes, but without the rest of
    # the everyday programs: the door opens with the share and shuts with it.
    here="$(cd "$(dirname "$0")/.." && pwd)"; lan() { sudo "$here/bin/sudosoc-lan" "$@"; }
    sudo pacman -S --noconfirm --needed samba wsdd >/dev/null 2>&1
    rules() { sudo firewall-cmd --zone=sudosoc-locked --list-rich-rules; }
    sudo sudosoc-mode locked >/dev/null; systemctl -q is-active firewalld.service; say $? "The firewall is up, and locked"
    ! rules | grep -q samba; say $? "The door is shut"
    mkdir -p "$HOME/others" /srv/day 2>/dev/null; sudo install -d -o "$USER" "/srv/day [1]"
    lan share "$HOME/others" && rules | grep -q '192.168.0.0/16.*samba'; say $? "It opens with the first folder, to the home network"
    ! rules | grep samba | grep -vqE '"(10\.|172\.16|192\.168|169\.254)'; say $? "and to nobody else"
    lan share "/srv/day [1]"; say $? "A folder outside /home"
    if [[ -e /etc/apparmor.d/usr.sbin.smbd ]]; then sudo apparmor_parser -Q /etc/apparmor.d/usr.sbin.smbd; say $? "AppArmor accepts what was written for it"; else echo "  [ ]  There is no AppArmor profile for Samba here"; fi
    sudo sudosoc-mode lab >/dev/null; sudo sudosoc-mode locked >/dev/null; rules | grep -q samba; say $? "It is still open after a change of mode"
    lan unshare others && rules | grep -q samba; say $? "And while one is left"
    lan unshare "day 1" && ! rules | grep -q samba; say $? "It shuts with the last"
    lan open phone && rules | grep -q kdeconnect && lan close phone && ! rules | grep -q "kdeconnect\|mdns"; say $? "The phone has a door of its own" ;;
open)
    out="$2"; make_files
    while read -r f prog; do
        kioclient exec "$d/$f" >"$out/open-$prog.log" 2>&1 &
        for _ in $(seq 40); do sleep 1; pgrep -u "$UID" -f "$prog" >/dev/null && break; done; sleep "${3:-9}"
        pgrep -u "$UID" -af "$prog" | grep -qF "$f"; say $? "$f is open in $prog"
        ${SHOT:-true} "$out/open-$prog.png"
        pkill -u "$UID" -f "$prog"; sleep 1
    done <<'L'
photo.jpg gwenview
note.pdf okular
clip.mp4 haruna
song.mp3 strawberry
note.docx soffice
box.zip ark
note.txt kate
page.html firefox
letter.eml thunderbird
keys.kdbx keepassxc
L
    ;;
*) sed -n '2,15p' "$0"; exit 2 ;;
esac
exit $bad
