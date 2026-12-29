# Comforts for bash that are not the prompt. Read by prompt.sh. Nothing here
# replaces a setting you have made yourself.

# A history worth searching: long, shared by all terminals, written as you go.
if [ "${HISTSIZE:-500}" = 500 ]; then HISTSIZE=50000; fi
if [ "${HISTFILESIZE:-500}" = 500 ]; then HISTFILESIZE=100000; fi
[ -n "${HISTCONTROL:-}" ] || HISTCONTROL=ignorespace        # start a line with a space to keep it out
shopt -s histappend checkwinsize
case "${PROMPT_COMMAND:-}" in *"history -a"*) ;; *) PROMPT_COMMAND="${PROMPT_COMMAND:+$PROMPT_COMMAND;}history -a" ;; esac

# Ctrl+R searches the history, Ctrl+T puts a file on the line, Alt+C changes folder.
if command -v fzf >/dev/null 2>&1; then
    if [ -z "${FZF_DEFAULT_OPTS:-}" ]; then
        printf -v __sudosoc_hex '#%02x%02x%02x ' ${__sudosoc_c[1]//;/ } ${__sudosoc_c[2]//;/ } ${__sudosoc_c[3]//;/ } ${__sudosoc_c[5]//;/ }
        read -r __d __l __r __u <<<"$__sudosoc_hex"
        export FZF_DEFAULT_OPTS="--height=45% --layout=reverse --border=sharp --prompt='❯ ' --pointer='▌' --color=bg+:$__d,fg+:#ffffff,hl:$__r,hl+:$__r,pointer:$__r,prompt:$__r,info:$__u,border:$__u,spinner:$__l,header:$__l"
        unset __d __l __r __u __sudosoc_hex
    fi
    eval "$(fzf --bash 2>/dev/null)"
fi

# A command that is not here: say which package has it.
if ! declare -F command_not_found_handle >/dev/null; then
    command_not_found_handle() {
        local p r='' o=''
        [ -t 2 ] && r=$'\e[31m' o=$'\e[0m'
        printf '%s%s: there is no such command%s\n' "$r" "$1" "$o" >&2
        if [ "${1#*/}" = "$1" ] && [ -t 2 ] && command -v pkgfile >/dev/null; then
            p="$(pkgfile -b -- "$1" 2>/dev/null | head -3)"
            [ -n "$p" ] && printf 'It comes with %s. To install it:  sudo pacman -S %s\n' "${p//$'\n'/ or }" "$(head -1 <<<"${p##*/}")" >&2
        fi
        return 127
    }
fi
