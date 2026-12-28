# Shell profile for the isolated lab terminal (mirrors the CKA exam setup).
[[ -f /usr/share/bash-completion/bash_completion ]] && source /usr/share/bash-completion/bash_completion
source <(kubectl completion bash)
alias k=kubectl
complete -o default -F __start_kubectl k
export EDITOR=vim KUBE_EDITOR=vim
export do='--dry-run=client -o yaml'
# Days 21 and up are chapters 1 and up.
cka_label=d${CKA_DAY:-??}
if [ "${CKA_DAY:-0}" -gt 20 ] 2>/dev/null; then cka_label=ch$((10#$CKA_DAY - 20)); fi
PS1='\[\e[36m\]cka:'"$cka_label"'\[\e[0m\] \[\e[2m\]${CKA_NS}\[\e[0m\] \w \$ '
cd /workspace
cat <<MSG
Isolated lab shell — namespace ${CKA_NS} is the default. Your files: /workspace/answers
All files in /workspace are deleted when you End this lab or switch days.
Shortcuts: k=kubectl, \$do='--dry-run=client -o yaml', tab completion enabled.
MSG
if [[ -n "${CKA_READY_NONCE:-}" ]]; then
  printf '\033]777;cka-ready;%s\007' "$CKA_READY_NONCE"
fi
