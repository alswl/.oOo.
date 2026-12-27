unalias rmhere 2>/dev/null || true

function rmhere {
  emulate -L zsh

  if (( $# > 1 )) || [[ $# == 1 && $1 != -f && $1 != --force ]]; then
    builtin print -u2 -- 'Usage: rmhere [-f|--force]'
    return 2
  fi

  local target=$PWD answer
  if [[ $target != /* || $target == / || ! . -ef $target ]]; then
    builtin print -u2 -- 'rmhere: cannot safely resolve the current directory'
    return 1
  fi

  if (( $# == 0 )); then
    if ! {
      builtin print -nu2 -- "Recursively remove ${(q)target}? Type yes to confirm: "
      builtin read -r answer
    } </dev/tty; then
      return 1
    fi
    [[ $answer == yes ]] || return 1
  fi

  if [[ ! . -ef $target ]]; then
    builtin print -u2 -- 'rmhere: the current directory changed'
    return 1
  fi
  builtin cd -- "${target:h}" && command \rm -rf -- "$target"
}
