# The SUDOSOC prompt. Sourced from ~/.bashrc; delete that line to be rid of it.
#
#    seif  SUDOSOC OS  ~/Projects/argus  main*  12s
#   ❯
#
# Who you are, on red; the system, on blue; then where you are, the git
# branch, how long the last command took if that was long, and its code if it
# failed. Over SSH the second plate names the machine instead. The colours are
# those of the current theme.
#
#   SUDOSOC_GREETING=0   before this line in ~/.bashrc: no picture in the first
#                        terminal after logging in
case $- in *i*) ;; *) return 0 2>/dev/null || exit 0 ;; esac
[ -n "${BASH_VERSION:-}" ] || return 0

# accent, deep, link, line, text, muted as "r;g;b"
__sudosoc_c=("148;22;32" "22;48;90" "127;163;216" "210;51;63" "230;226;218" "143;147;155")
if [ -r "${XDG_STATE_HOME:-$HOME/.local/state}/sudosoc/prompt" ]; then
    mapfile -t -n 6 __sudosoc_t <"${XDG_STATE_HOME:-$HOME/.local/state}/sudosoc/prompt"
    [ "${#__sudosoc_t[@]}" -eq 6 ] && __sudosoc_c=("${__sudosoc_t[@]}")
    unset __sudosoc_t
fi
__sudosoc_name="$(. /etc/os-release 2>/dev/null; printf '%s' "${NAME:-Linux}")"

__sudosoc_prompt() {
    local rc=$? took='' branch='' failed='' where="$__sudosoc_name" tip='❯'
    local fg='\[\e[38;2;' bg='\[\e[48;2;' m='m\]' off='\[\e[0m\]' b='\[\e[1m\]'
    local a="${__sudosoc_c[0]}" d="${__sudosoc_c[1]}" l="${__sudosoc_c[2]}" r="${__sudosoc_c[3]}" t="${__sudosoc_c[4]}" u="${__sudosoc_c[5]}"
    if [ -n "${__sudosoc_at:-}" ]; then
        took=$((SECONDS - __sudosoc_at)); __sudosoc_at=''
        if [ "$took" -lt 5 ]; then took=''
        elif [ "$took" -lt 60 ]; then took="  ${fg}${u}${m}${took}s"
        else took="  ${fg}${u}${m}$((took / 60))m $((took % 60))s"; fi
    fi
    [ "$rc" -ne 0 ] && failed="  ${fg}${r}${m}failed ${rc}"
    if branch="$(git symbolic-ref --short HEAD 2>/dev/null)"; then
        local dirty=''
        git diff --quiet --ignore-submodules HEAD 2>/dev/null || dirty='*'
        branch="  ${fg}${l}${m}${branch//[\\\$\`]/}${dirty}"
    fi
    [ -n "${SSH_CONNECTION:-}" ] && where='\h'
    [ "$EUID" -eq 0 ] && tip='#'
    if [ "$TERM" = linux ]; then              # the bare console: 16 colours, few characters
        [ "$EUID" -eq 0 ] || tip='>'
        PS1="\[\e[1;37;41m\] \u \[\e[44m\] ${where} ${off} ${b}\w${off}${rc:+$([ "$rc" -ne 0 ] && printf '  failed %s' "$rc")}\n${tip} "
        return
    fi
    PS1="${b}${fg}255;255;255${m}${bg}${a}${m} \u ${bg}${d}${m} ${where} ${off} ${b}${fg}${t}${m}\w${off}${branch}${took}${failed}${off}\n${b}${fg}${r}${m}${tip}${off} "
}
# Printed after a line is entered and before it runs; leaves no trace but the time.
PS0="${PS0:-}"'${__sudosoc_n[__sudosoc_at=SECONDS]}'
__sudosoc_n=()
PS2="\[\e[38;2;${__sudosoc_c[5]}m\]  ... \[\e[0m\]"
case "${PROMPT_COMMAND:-}" in
    *__sudosoc_prompt*) ;;
    *) PROMPT_COMMAND="__sudosoc_prompt${PROMPT_COMMAND:+;$PROMPT_COMMAND}" ;;
esac

# The mark and the machine, once: in the first terminal after logging in.
if [ "${SUDOSOC_GREETING:-1}" != 0 ] && [ "$TERM" != linux ] && [ -z "${SSH_CONNECTION:-}" ] && [ "${SHLVL:-1}" -le 2 ] \
    && [ -w "${XDG_RUNTIME_DIR:-/nowhere}" ] && [ ! -e "$XDG_RUNTIME_DIR/sudosoc-greeted" ] && command -v fastfetch >/dev/null 2>&1; then
    : >"$XDG_RUNTIME_DIR/sudosoc-greeted"
    fastfetch
fi
