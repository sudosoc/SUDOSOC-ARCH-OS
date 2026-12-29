# The SUDOSOC prompt. Sourced from ~/.bashrc; delete that line to be rid of it.
#
#    seif  SUDOSOC ARCH OS  ~/Projects/argus  main*  LAB  12s  failed 2
#   ❯
#
# Who you are, on red; the system, on blue (over SSH, the machine); where you
# are; the git branch; LAB while the system is in lab mode, so an open machine
# is never forgotten; how long the last command took if that was long, and its
# code if it failed. The colours are those of the theme.
#
# Five shapes: slash blocks angled minimal classic. SUDOSOC Terminal changes
# them from its Customise panel, or:  sudosoc-terminal set prompt=blocks
#
#   SUDOSOC_GREETING=0   before this line in ~/.bashrc: no picture in the first
#                        terminal after logging in
#
# It also tells SUDOSOC Terminal how each command went, for the status bar;
# keeps the command journal while that is on; and, while a scope is set, asks
# sudosoc-scope before a security tool runs.
case $- in *i*) ;; *) return 0 2>/dev/null || exit 0 ;; esac
[ -n "${BASH_VERSION:-}" ] || return 0

__sudosoc_state="${XDG_STATE_HOME:-$HOME/.local/state}/sudosoc"
__sudosoc_run="${XDG_RUNTIME_DIR:-/nowhere}/sudosoc-terminal"
[ -n "${SUDOSOC_TERMINAL:-}" ] && [ -w "$__sudosoc_run" ] || __sudosoc_run=''
__sudosoc_name="$(. /etc/os-release 2>/dev/null; printf '%s' "${NAME:-Linux}")"
__sudosoc_tools=(nmap masscan rustscan naabu zmap unicornscan hping3 nikto gobuster ffuf feroxbuster wfuzz dirb dirsearch sqlmap
    hydra medusa ncrack crackmapexec netexec nxc enum4linux enum4linux-ng smbclient smbmap rpcclient evil-winrm whatweb wpscan nuclei
    httpx katana nc ncat telnet onesixtyone snmpwalk responder)
__sudosoc_n=() __sudosoc_wrapped=() __sudosoc_seen='' __sudosoc_count=0
[ -n "${PROMPT_DIRTRIM:-}" ] || PROMPT_DIRTRIM=4

# Colours and shape, read again at each prompt so a change shows in every open
# shell. No program is started for it.
__sudosoc_look() {
    local f lines=()
    # accent deep link line text muted success warning plate git error, as "r;g;b"
    __sudosoc_c=("148;22;32" "22;48;90" "127;163;216" "210;51;63" "230;226;218" "143;147;155" "94;154;107" "192;138;46" "27;30;35" "168;107;139" "210;51;63")
    __sudosoc_style=slash
    for f in "$__sudosoc_state/prompt" ${__sudosoc_run:+"$__sudosoc_run/prompt"}; do
        [ -r "$f" ] || continue
        mapfile -t -n 11 lines <"$f"
        [ "${#lines[@]}" -ge 6 ] && __sudosoc_c=("${lines[@]}" "${__sudosoc_c[@]:${#lines[@]}}")
    done
    [ -r "$__sudosoc_state/prompt-style" ] && read -r __sudosoc_style <"$__sudosoc_state/prompt-style"
    # The slanted edges are in a font of ours; a machine without it gets plain ones.
    [ "$__sudosoc_style" != slash ] || [ -e /usr/share/fonts/sudosoc/SUDOSOCSlash.ttf ] || __sudosoc_style=blocks
    __sudosoc_mode=''
    [ -r /var/lib/sudosoc/mode ] && read -r __sudosoc_mode </var/lib/sudosoc/mode
}

# __sudosoc_plate BACKGROUND TEXT-COLOUR TEXT - one more plate on the line
__sudosoc_plate() {
    local fg='\[\e[38;2;' bg='\[\e[48;2;' m='m\]' off='\[\e[0m\]' edge=''
    case "$__sudosoc_style" in
        slash)  edge=$'\ue0bc'; [ -n "$__sudosoc_last" ] || __sudosoc_line+="${fg}$1${m}"$'\ue0ba' ;;
        angled) edge=$'\ue0b0' ;;
    esac
    if [ -n "$edge" ] && [ "$__sudosoc_last" = "$1" ]; then     # the same plate goes on: a thin line
        [ "$edge" = $'\ue0bc' ] && edge=$'\ue0bd' || edge=$'\ue0b1'
        __sudosoc_line+="${off}${bg}$1${m}${fg}${__sudosoc_c[5]}${m}${edge}"'\[\e[1m\]'
    elif [ -n "$edge" ] && [ -n "$__sudosoc_last" ]; then __sudosoc_line+="${off}${fg}${__sudosoc_last}${m}${bg}$1${m}${edge}"'\[\e[1m\]'; fi
    __sudosoc_line+="${bg}$1${m}${fg}$2${m} $3 "
    __sudosoc_last="$1"
}

__sudosoc_prompt() {
    local rc=$? now="${EPOCHREALTIME//[!0-9]/}" took=0 took_text='' branch='' dirty='' where="$__sudosoc_name" tip='❯' cmd='' n=''
    local fg='\[\e[38;2;' m='m\]' off='\[\e[0m\]' b='\[\e[1m\]' mark_a='' mark_b='' ran="${__sudosoc_at:-}"
    [ -n "$ran" ] && took=$((now - ran))
    __sudosoc_at=''
    __sudosoc_look
    local a="${__sudosoc_c[0]}" d="${__sudosoc_c[1]}" l="${__sudosoc_c[2]}" r="${__sudosoc_c[3]}" t="${__sudosoc_c[4]}" u="${__sudosoc_c[5]}"
    local w="${__sudosoc_c[7]}" p="${__sudosoc_c[8]}" g="${__sudosoc_c[9]}" e="${__sudosoc_c[10]}"
    if [ "$took" -ge 3600000000 ]; then took_text="$((took / 3600000000))h $((took / 60000000 % 60))m"
    elif [ "$took" -ge 60000000 ]; then took_text="$((took / 60000000))m $((took / 1000000 % 60))s"
    elif [ "$took" -ge 5000000 ]; then took_text="$((took / 1000000))s"; fi
    if branch="$(git symbolic-ref --short HEAD 2>/dev/null)"; then
        git diff --quiet --ignore-submodules HEAD 2>/dev/null || dirty='*'
        branch="${branch//[\\\$\`]/}"
    fi
    [ -n "${SSH_CONNECTION:-}" ] && where='\h'
    [ "$EUID" -eq 0 ] && tip='#'

    if [ -n "$ran" ] && { [ -n "$__sudosoc_run" ] || [ -e "$__sudosoc_state/journal" ]; }; then
        cmd="$(HISTTIMEFORMAT='' builtin history 1)"
        read -r n cmd <<<"${cmd//$'\n'/ ; }"
        # Not in the history, not remembered here either.
        [ "$n" != "$__sudosoc_seen" ] || cmd=''
        __sudosoc_seen="$n"
    fi
    if [ -n "$__sudosoc_run" ]; then
        [ -n "$ran" ] && __sudosoc_count=$((__sudosoc_count + 1))
        printf '%s\n' idle "$__sudosoc_count" "$rc" "$took" "$branch" "$dirty" "$cmd" >"$__sudosoc_run/$$" 2>/dev/null
        # Where a prompt starts, where typing starts, and how the last command went.
        printf '\e]133;D;%s\a' "$rc"
        mark_a='\[\e]133;A\a\]' mark_b='\[\e]133;B\a\]'
    fi
    if [ -n "$cmd" ] && [ -e "$__sudosoc_state/journal" ]; then __sudosoc_write "$rc" "$took" "$cmd"; fi
    __sudosoc_scope

    if [ "$TERM" = linux ]; then              # the bare console: 16 colours, few characters
        [ "$EUID" -eq 0 ] || tip='>'
        PS1="\[\e[1;37;41m\] \u \[\e[44m\] ${where} ${off} ${b}\w${off}$([ "$rc" -ne 0 ] && printf '  failed %s' "$rc")\n${tip} "
        return
    fi
    PS2="${fg}${u}${m}  ... ${off}"
    local tail='' lab=''
    [ "$__sudosoc_mode" = lab ] && lab=LAB
    [ -n "$took_text" ] && tail+="  ${fg}${u}${m}${took_text}"
    [ "$rc" -ne 0 ] && tail+="  ${fg}${e}${m}failed ${rc}"
    case "$__sudosoc_style" in
        minimal)
            __sudosoc_line="${b}${fg}${r}${m}\u${off}${fg}${u}${m} in ${b}${fg}${t}${m}\w${off}"
            [ -n "$branch" ] && __sudosoc_line+="${fg}${u}${m} on ${fg}${g}${m}${branch}${dirty}"
            [ -n "$lab" ] && __sudosoc_line+="  ${b}${fg}${w}${m}${lab}${off}" ;;
        classic)
            [ "$tip" = '#' ] || tip='$'
            [ -n "${SSH_CONNECTION:-}" ] || where=sudosoc
            PS1="${mark_a}${lab:+${b}${fg}${w}${m}(lab) ${off}}${fg}${u}${m}[${b}${fg}${r}${m}\u${off}${fg}${u}${m}@${where} ${b}${fg}${t}${m}\W${off}${branch:+ ${fg}${g}${m}${branch}${dirty}}${fg}${u}${m}]${tail:+${tail# }}${off}${fg}${r}${m}${tip}${off} ${mark_b}"
            return ;;
        *)
            __sudosoc_line="$b" __sudosoc_last=''
            __sudosoc_plate "$a" '255;255;255' '\u'
            __sudosoc_plate "$d" '255;255;255' "$where"
            __sudosoc_plate "$p" "$t" '\w'
            [ -n "$branch" ] && __sudosoc_plate "$p" "$g" "${branch}${dirty}"
            [ -n "$lab" ] && __sudosoc_plate "$w" '10;11;13' "$lab"
            case "$__sudosoc_style" in
                slash)  __sudosoc_line+="${off}${fg}${__sudosoc_last}${m}"$'\ue0bc' ;;
                angled) __sudosoc_line+="${off}${fg}${__sudosoc_last}${m}"$'\ue0b0' ;;
            esac
            __sudosoc_line+="$off" ;;
    esac
    PS1="${mark_a}${__sudosoc_line}${tail}${off}\n${b}${fg}${r}${m}${tip}${off} ${mark_b}"
}

# The journal: one line per command, for whoever has to write the report.
__sudosoc_write() {
    local f="${XDG_DATA_HOME:-$HOME/.local/share}/sudosoc/journal" day at s="$1" cmd="$3"
    printf -v day '%(%F)T' -1; printf -v at '%(%F %T)T' -1
    [ -d "$f" ] || (umask 077; mkdir -p "$f")
    [ -e "$f/$day.tsv" ] || (umask 077; printf 'time\tfolder\tcode\tseconds\tcommand\n' >"$f/$day.tsv")
    printf '%s\t%s\t%s\t%s.%s\t%s\n' "$at" "$PWD" "$s" "$(($2 / 1000000))" "$(($2 / 100000 % 10))" "${cmd//$'\t'/ }" >>"$f/$day.tsv"
}

# While a scope is set, the tools that reach out to a target ask first. A tool
# started some other way (a script, a full path, "command nmap") does not.
__sudosoc_ask() { sudosoc-scope check "$@" && command "$@"; }
__sudosoc_scope() {
    local t on=''
    [ -s "$__sudosoc_state/scope" ] && on=1
    if [ -n "$on" ] && [ "${#__sudosoc_wrapped[@]}" -eq 0 ] && [ -x /usr/local/bin/sudosoc-scope ]; then
        for t in "${__sudosoc_tools[@]}" sudo; do
            declare -F -- "$t" >/dev/null || alias -- "$t" >/dev/null 2>&1 && continue
            eval "function $t { __sudosoc_ask $t \"\$@\"; }"
            __sudosoc_wrapped+=("$t")
        done
    elif [ -z "$on" ] && [ "${#__sudosoc_wrapped[@]}" -gt 0 ]; then
        unset -f -- "${__sudosoc_wrapped[@]}"
        __sudosoc_wrapped=()
    fi
}

# Printed after a line is entered and before it runs: keeps the time, and tells
# the terminal that something is running.
__sudosoc_start() { printf '%s\n' run "$__sudosoc_count" "$__sudosoc_at" >"$__sudosoc_run/$$" 2>/dev/null; printf '\e]133;C\a'; }
PS0="${PS0:-}"'${__sudosoc_n[__sudosoc_at=${EPOCHREALTIME//[!0-9]/}]}'
[ -n "$__sudosoc_run" ] && PS0+='$(__sudosoc_start)'
case "${PROMPT_COMMAND:-}" in
    *__sudosoc_prompt*) ;;
    *) PROMPT_COMMAND="__sudosoc_prompt${PROMPT_COMMAND:+;$PROMPT_COMMAND}" ;;
esac
__sudosoc_look
[ -r /usr/share/sudosoc/shell.sh ] && . /usr/share/sudosoc/shell.sh
if [ -n "$__sudosoc_run" ] || [ -e "$__sudosoc_state/journal" ]; then
    __sudosoc_seen="$(HISTTIMEFORMAT='' builtin history 1)"
    read -r __sudosoc_seen _ <<<"$__sudosoc_seen"
fi

# The mark and the machine, once: in the first terminal after logging in.
if [ "${SUDOSOC_GREETING:-1}" != 0 ] && [ ! -e "$__sudosoc_state/no-greeting" ] && [ "$TERM" != linux ] && [ -z "${SSH_CONNECTION:-}" ] \
    && [ "${SHLVL:-1}" -le 2 ] && [ -w "${XDG_RUNTIME_DIR:-/nowhere}" ] && [ ! -e "$XDG_RUNTIME_DIR/sudosoc-greeted" ] \
    && command -v fastfetch >/dev/null 2>&1; then
    : >"$XDG_RUNTIME_DIR/sudosoc-greeted"
    fastfetch --color-keys "38;2;${__sudosoc_c[3]}" --color-title "1;38;2;${__sudosoc_c[4]}"
fi
