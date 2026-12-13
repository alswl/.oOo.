if [[ "$OSTYPE" == darwin* ]]; then
  # Drop the old aliases when this file is sourced again in an existing shell.
  unalias clean-{homebrew,coursier,pip,yarn,docker-machine,docker-machne,minikube} \
    clean-{npm-cacache,pnpm,sbt-boot,npm-tarball,m2,lima,netease-music-cache} \
    clean-{dev,ws}-{go-pkg-mod,node-modules,venv} 2>/dev/null || true
  unfunction clean-docker-machine clean-minikube clean-netease-music-cache 2>/dev/null || true

  typeset -g _clean_cache_script="${${(%):-%x}:A:h:h}/.local/bin/clean-cache.py"

  function clean-homebrew clean-coursier clean-pip clean-yarn clean-go-build \
      clean-jetbrains clean-jetbrains-support \
      clean-npm-cacache clean-pnpm clean-sbt-boot clean-npm-tarball \
      clean-dev-go-pkg-mod clean-dev-node-modules clean-dev-venv clean-ws-go-pkg-mod \
      clean-ws-node-modules clean-ws-venv clean-m2 clean-lima clean-codex {
    emulate -L zsh
    command python3 "$_clean_cache_script" "$0" "$@"
  }

fi
