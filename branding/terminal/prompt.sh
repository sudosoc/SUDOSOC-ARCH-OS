# The SUDOSOC prompt. Sourced from ~/.bashrc; delete that line to be rid of it.
#
#   ▌~/Projects/argus  main*  ❯
#
# The bar on the left is blue, and red after a command that failed.
case $- in *i*) ;; *) return 0 2>/dev/null || exit 0 ;; esac
[ -n "${BASH_VERSION:-}" ] || return 0

__sudosoc_prompt() {
    local rc=$? bar='\[\e[38;2;63;111;184m\]' branch='' dirty=''
    [ "$rc" -ne 0 ] && bar='\[\e[38;2;210;51;63m\]'
    if branch="$(git symbolic-ref --short HEAD 2>/dev/null)"; then
        git diff --quiet --ignore-submodules HEAD 2>/dev/null || dirty='*'
        branch="  \[\e[38;2;127;163;216m\]${branch//\\/}${dirty}"
    fi
    local who='' tip='❯' edge='▌'
    # The bare console has neither character and shows a box instead.
    [ "$TERM" = linux ] && { tip='>'; edge='|'; }
    [ -n "${SSH_CONNECTION:-}" ] && who='\[\e[38;2;143;147;155m\]\u@\h '
    [ "$EUID" -eq 0 ] && tip='#'
    PS1="${bar}${edge}${who}\[\e[1;38;2;230;226;218m\]\w\[\e[0m\]${branch}  \[\e[38;2;210;51;63m\]${tip}\[\e[0m\] "
}
case "${PROMPT_COMMAND:-}" in
    *__sudosoc_prompt*) ;;
    *) PROMPT_COMMAND="__sudosoc_prompt${PROMPT_COMMAND:+;$PROMPT_COMMAND}" ;;
esac
