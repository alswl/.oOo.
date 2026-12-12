<div align="center">

# `.oOo.`

**A decade of Linux &amp; macOS dotfiles, still in daily use.**

A personal collection of Linux and macOS configurations refined over more than a
decade. Feel free to explore, borrow, and adapt.

[Chinese](README_zh.md)

</div>

---

## Philosophy

This repository is a single, self-contained `$HOME`: every file lives where it
would in a home directory, so installation is little more than creating a set of
symlinks.

Tools come and go, but muscle memory remains. Retired configurations are moved to
[`archived/`](archived/) rather than deleted, keeping the reasoning behind past
choices legible.

## Layout

| Path            | Description                                                              |
| --------------- | ------------------------------------------------------------------------ |
| `.*`            | Cross-platform dotfiles for zsh, tmux, screen, git, ctags, and editors   |
| `.zshrc.etc.d/` | Modular zsh snippets sourced as needed (Docker, Kubernetes, secrets, etc.) |
| `mac/`          | macOS-only files: Phoenix, Karabiner, LaunchAgents, and app support files |
| `linux/`        | Linux-only dotfiles                                                      |
| `local/bin/`    | Around 110 personal scripts; see [Toolbox](#toolbox)                     |
| `archived/`     | Retired configurations kept for reference                               |

## Configurations

Actively maintained: **zsh** · **tmux / screen** · **git** · **IdeaVim** ·
**Obsidian Vim** · **fonts** · **Phoenix** (a macOS tiling window manager) ·
**Karabiner** · **xbar**.

Browser keyboard customizations have converged on
**[Surfingkeys](.surfingkeys.js)**. Earlier configurations for Vimperator,
Pentadactyl, Vimium, cVim, and VimFx are now archived.

Split into separate repositories:

- **vim** → [miv][]
- **awesome** (window manager) → [awesome][]

Superseded and archived: Xmodmap (replaced by Ergodox), xmonad and xmobar
(replaced by awesome), and mjolnir, slate, and amethyst (replaced by Phoenix).

## Toolbox

`local/bin/` contains more than a hundred small scripts that glue the workflow
together. Here are a few highlights.

### Markdown and clipboard conversion

These scripts make it easy to move rich text among editors, browsers, Feishu,
and WeRead.

| Script                                | Purpose                                                     |
| ------------------------------------- | ----------------------------------------------------------- |
| `paste-{md,html,rtf}-to-{md,html,rtf}` | Convert among clipboard formats; `-copy` variants write back to the clipboard |
| `paste-weread-to-md`                  | Convert WeRead highlights to Markdown                       |
| `paste-simplemind-outline-to-md`      | Convert a SimpleMind outline to Markdown                    |
| `image-from-clipboard-to-png-*`       | Save a clipboard image as PNG and generate a Markdown reference |
| `format-gfm` · `gh-md-toc`            | Format GitHub Flavored Markdown and generate a table of contents |
| `remark` · `reveal`                   | Build remark or reveal.js slides from Markdown              |

### Networking and proxies

| Script                            | Purpose                                                        |
| --------------------------------- | -------------------------------------------------------------- |
| `myip` · `myip-*`                 | Query the public IP through multiple sources (dig, ipinfo, ip.sb, ipip, etc.) |
| `ddns-by-{cloudflare,dnspod}`     | Update dynamic DNS; `-wan` variants use the public IP           |
| `shadowsocks_client_start_*`      | Start regional Shadowsocks clients (HK, JP, or HA)              |
| `socks5proxywrapper` · `dig-http` | Wrap SOCKS5/HTTP proxies and provide an HTTP-based dig utility  |

### Images and media

| Script                           | Purpose                                  |
| -------------------------------- | ---------------------------------------- |
| `tinypng`                        | Compress images through TinyPNG          |
| `resize-img` · `-800/1200/2000`  | Batch-resize images to a target width    |
| `mov2gif`                        | Convert a `.mov` screen recording to GIF |
| `svg2icns`                       | Convert SVG to a macOS `.icns` icon set  |
| `qrdecode`                       | Decode QR codes                          |

### Git and development

| Script                        | Purpose                                  |
| ----------------------------- | ---------------------------------------- |
| `git-archive-zip`             | Package a repository as `xxx.git.zip`    |
| `git-code-numbers-by-authors` | Count lines of code by author            |
| `git-repo-archive`            | Replace a restorable repo with README.md + archive.json; custom Git hooks are not preserved (`--discard-ignored` skips the ignored-files prompt) |
| `git-repo-unarchive`          | Restore an archived repo from its archive.json |
| `git-worktree-new`            | Create a worktree and independent submodule checkouts using local Git objects; copy matching uv environments from the source checkout, else sync offline (including submodules); `--no-sync` skips dependency initialization |
| `homebrew-using-mirror`       | Switch Homebrew to a mirror              |
| `check-brew-cask-upgrade`     | Quickly check for Homebrew cask upgrades |
| `terminfo-remote-install` · `-{ghostty,kitty}` | Install the local terminal terminfo on ssh hosts, fixing `TERM` init errors in remote ncurses programs |

`gwtncd` creates and enters a worktree. Register trusted local functions with `gwtncd_register <function>`. Each function receives the new worktree's absolute path before the shell enters it. Use `gwtncd --no-sync` to skip dependency setup and extensions. The Vease extension links an existing user-level Chromium cache.

### Desktop glue

| Script                       | Purpose                                                       |
| ---------------------------- | ------------------------------------------------------------- |
| `fcitx-remote-osa`           | Switch the macOS input method with osascript                  |
| `apple-music-playing`        | Print the track currently playing in Apple Music              |
| `bing-wallpaper.sh`          | Download the Bing image of the day                            |
| `trash-put`                  | Implement `trash-put` with the macOS `trash` command          |
| `iterm2-{recv,send}-zmodem.sh` | Use `rz` and `sz` in iTerm2                                 |

> The full inventory is one `ls local/bin/` away. Each script is small and
> self-explanatory.

## Installation

```bash
# 1. Prerequisites: zsh, Oh My Zsh, and zsh-autosuggestions
brew install zsh                # or: apt-get install zsh
sh -c "$(curl -fsSL https://raw.githubusercontent.com/ohmyzsh/ohmyzsh/master/tools/install.sh)"
git clone https://github.com/zsh-users/zsh-autosuggestions \
  "${ZSH_CUSTOM:-$HOME/.oh-my-zsh/custom}/plugins/zsh-autosuggestions"

# 2. Clone
cd YOUR_REPO_PARENT_PATH
git clone https://github.com/alswl/.oOo. && cd .oOo.

# 3. Symlink cross-platform dotfiles into $HOME
#    (.[!.]* skips . and ..; the case guard skips repository metadata and system files)
for f in .[!.]*; do
  case "$f" in .git|.gitignore|.DS_Store|.idea|.claude|.codex) continue ;; esac
  ln -sfn "$(pwd)/$f" "$HOME/$f"
done
[ -e "$HOME/.gitconfig" ] || cp "$(pwd)/_.gitconfig" "$HOME/.gitconfig"

# 4. Link personal scripts
mkdir -p "$HOME/.local/bin" "$HOME/.local/etc"
ln -s "$(pwd)"/local/bin/* "$HOME/.local/bin/"
ln -s "$(pwd)"/local/etc/* "$HOME/.local/etc/"
```

Run the installer to link home dotfiles, per-file `~/.config/<app>` configs,
scripts under `~/.local/bin`, and the global Codex and Claude instructions.
Codex uses `$CODEX_HOME/AGENTS.md` and defaults to `~/.codex/AGENTS.md`.
Claude uses `~/.claude/CLAUDE.md`. The installer preserves existing standalone files.

```bash
local/bin/oOo-install
```

<details>
<summary><b>Additional macOS steps</b></summary>

```bash
cd YOUR_REPO_PATH
for f in mac/.[!.]*; do
  base=${f##*/}
  case "$base" in .DS_Store|*.swp) continue ;; esac
  ln -sfn "$(pwd)/$f" "$HOME/$base"
done
ln -s "$(pwd)/mac/phoenix/dist/phoenix.js" "$HOME/.phoenix.js"
ln -s "$(pwd)/mac/_Library/Application Support/Karabiner/private.xml" \
  "$HOME/Library/Application Support/Karabiner/private.xml"
ln -s "$(pwd)/mac/_config/karabiner/karabiner.json" "$HOME/.config/karabiner/karabiner.json"
```

</details>

<details>
<summary><b>Additional Linux steps</b></summary>

```bash
cd YOUR_REPO_PATH
for f in linux/.[!.]*; do
  ln -sfn "$(pwd)/$f" "$HOME/${f##*/}"
done
```

</details>

## xbar menu bar utilities

The plugins in
[`mac/Library/Application Support/xbar/plugins/`](<mac/Library/Application Support/xbar/plugins/>)
provide small, self-contained controls for macOS. Their filenames follow xbar's
refresh-interval convention (`5s`, `1m`).

### `launch-agents.1m.sh`

Groups user (`~/Library/LaunchAgents`) and system-installed
(`/Library/LaunchAgents`) jobs, shows their launchd state, and provides start,
stop, restart, enable, disable, and Finder actions. `LaunchDaemons` are
intentionally excluded because managing them requires administrator privileges.
It uses the macOS-provided `launchctl` and `plutil` tools.

### `local-relay.1m.sh`

Toggles a local [GOST](https://github.com/ginuerzh/gost) HTTP forwarding process
and shows its PID, uptime, connection count, and latest log line. The defaults
forward `127.0.0.1:1234` to `127.0.0.1:1235`.

### `gost-claude.5s.sh`

Toggles an authenticated [GOST](https://github.com/ginuerzh/gost) TLS proxy,
listening on `127.0.0.1:1236`, and reports runtime and connection details. The
remote endpoint and credentials live in a separate local environment file.

From the repository root, install [xbar](https://xbarapp.com/) and GOST, then
link the plugins:

```bash
brew install --cask xbar
brew install gost

local/bin/xbar-plugins-mgr.py sync
```

Enablement lives in the commented TOML file
`mac/Library/Application Support/xbar/plugins.toml`.
Per-machine overrides go into a gitignored `plugins.local.toml` beside it;
its entries win by key and may add plugins:

```toml
# plugins.local.toml — this machine only
[plugins]
"gost-claude.5s.sh" = true
```

To merge plugins declared by another dotfiles repository, pass its root as an
additional `--repo` argument. Use `status` to inspect the links and `-n` to
preview a sync.

```bash
local/bin/xbar-plugins-mgr.py sync --repo /path/to/dotfiles-extends-ali
local/bin/xbar-plugins-mgr.py status --repo /path/to/dotfiles-extends-ali
```

For `gost-claude`, create its local configuration beside the plugin:

```bash
cp "$PLUGIN_SOURCE/gost-claude.env.template" "$PLUGIN_SOURCE/gost-claude.env"
chmod 600 "$PLUGIN_SOURCE/gost-claude.env"
```

Set `GOST_USER`, `GOST_PASSWORD`, and `GOST_REMOTE` in that file.
Both GOST plugins accept `AUTO_START=true` in their gitignored `.env`
(`gost-claude.env`, `local-relay.env`) to start on menu refresh; a manual
Stop pauses it until the next manual Start.
`gost-claude.env` is gitignored; keep real credentials out of version control.
`local-relay` needs no env file; copy `local-relay.env.template` to
`local-relay.env` only to enable `AUTO_START` or change its ports.

## Phoenix: tiling window management for macOS

Phoenix provides keyboard-driven, JavaScript-scriptable window management. See
the blog post
[*Windows management for hacker*](https://blog.alswl.com/2016/04/windows-management-for-hacker/)
for more details.

| Application launch | Window switch | Window movement |
| --- | --- | --- |
| ![](./mac/phoenix/_asserts/application-launch.gif) | ![](./mac/phoenix/_asserts/application-switch.gif) | ![](./mac/phoenix/_asserts/window.gif) |

## Related projects

- [miv][] — Vim configuration
- [awesome][] — Awesome window manager configuration

[.oOo.]: https://github.com/alswl/.oOo.
[awesome]: https://github.com/alswl/awesome
[miv]: https://github.com/alswl/miv
