<div align="center">

# `.oOo.`

**十余年打磨、至今每天在用的 Linux / macOS 配置合集。**

拿去参考，随意取用。

[English](README.md)

</div>

---

## 理念

整个仓库就是一份完整、自包含的 `$HOME`：每个文件都放在它在家目录里该在的位置，
安装无非是创建一组软链接。

工具会来会走，留下的是肌肉记忆。淘汰的配置不会被删除，而是退役进
[`archived/`](archived/)，让「当年为什么这么选」的痕迹依然可读。

## 目录结构

| 路径            | 说明                                                        |
| --------------- | ----------------------------------------------------------- |
| `.*`            | 跨平台 dotfiles：zsh、tmux、screen、git、ctags 和各类编辑器 |
| `.zshrc.etc.d/` | 模块化 zsh 片段，按需 source（Docker、Kubernetes、secrets 等） |
| `mac/`          | 仅 macOS：Phoenix、Karabiner、LaunchAgents 和 App 支持文件   |
| `linux/`        | 仅 Linux 的 dotfiles                                        |
| `local/bin/`    | 约 110 个自用脚本，参见[工具箱](#工具箱)                    |
| `archived/`     | 退役配置，留档参考                                          |

## 配置

正在维护：**zsh** · **tmux / screen** · **git** · **IdeaVim** ·
**Obsidian Vim** · **fonts** · **Phoenix**（macOS 平铺窗口管理器）·
**Karabiner** · **xbar**。

浏览器按键已统一收敛到 **[Surfingkeys](.surfingkeys.js)**；早年的 Vimperator、
Pentadactyl、Vimium、cVim 和 VimFx 配置现已归档。

已拆分为独立仓库：

- **vim** → [miv][]
- **awesome**（窗口管理器）→ [awesome][]

被取代并归档：Xmodmap（→ Ergodox）、xmonad 和 xmobar（→ awesome），以及
mjolnir、slate 和 amethyst（→ Phoenix）。

## 工具箱

`local/bin/` 里攒了一百多个小脚本，是整套工作流的黏合剂。下面挑几个有特色的介绍。

### Markdown 与剪贴板互转

在编辑器、浏览器、飞书和微信读书之间搬运富文本时最趁手的一批工具。

| 脚本                                  | 用途                                                   |
| ------------------------------------- | ------------------------------------------------------ |
| `paste-{md,html,rtf}-to-{md,html,rtf}` | 剪贴板格式互转全矩阵，`-copy` 变体直接回填剪贴板     |
| `paste-weread-to-md`                  | 微信读书划线笔记 → Markdown                            |
| `paste-simplemind-outline-to-md`      | SimpleMind 脑图大纲 → Markdown                         |
| `image-from-clipboard-to-png-*`       | 剪贴板图片落地为 PNG，并生成 Markdown 引用             |
| `format-gfm` · `gh-md-toc`            | GitHub Flavored Markdown 格式化和目录生成              |
| `remark` · `reveal`                   | 由 Markdown 生成 remark 或 reveal.js 幻灯片            |

### 网络与代理

| 脚本                              | 用途                                                  |
| --------------------------------- | ----------------------------------------------------- |
| `myip` · `myip-*`                 | 多种出口 IP 探测源（dig、ipinfo、ip.sb、ipip 等）     |
| `ddns-by-{cloudflare,dnspod}`     | 动态 DNS 更新，`-wan` 变体使用公网 IP                 |
| `shadowsocks_client_start_*`      | 按区域（HK、JP、HA）拉起 Shadowsocks 客户端           |
| `socks5proxywrapper` · `dig-http` | SOCKS5/HTTP 代理包装和 HTTP 版 dig                    |

### 图片与媒体

| 脚本                             | 用途                              |
| -------------------------------- | --------------------------------- |
| `tinypng`                        | 调用 TinyPNG 压图                 |
| `resize-img` · `-800/1200/2000`  | 按目标宽度批量缩放图片            |
| `mov2gif`                        | 录屏 `.mov` → GIF                 |
| `svg2icns`                       | SVG → macOS `.icns` 图标集        |
| `qrdecode`                       | 解二维码                          |

### Git 与开发

| 脚本                          | 用途                        |
| ----------------------------- | --------------------------- |
| `git-archive-zip`             | 把仓库打包成 `xxx.git.zip`  |
| `git-code-numbers-by-authors` | 按作者统计代码量            |
| `git-repo-archive`            | 确认仓库可还原后，将其替换为 README.md + archive.json；自定义 Git hooks 不会保留（有忽略文件时需确认，`--discard-ignored` 跳过） |
| `git-repo-unarchive`          | 从 archive.json 还原仓库 |
| `git-worktree-new`            | 创建 worktree，使用本地 Git 对象独立检出子模块；主仓与子模块的 uv 环境优先从源 checkout 拷贝，否则离线初始化（`--no-sync` 跳过）；缺少本地 Git 对象的子模块提示并跳过，依赖缓存不足时报错且不联网回退 |
| `homebrew-using-mirror`       | 一键切换 Homebrew 镜像源    |
| `check-brew-cask-upgrade`     | 快速检查 Homebrew cask 更新 |
| `terminfo-remote-install` · `-{ghostty,kitty}` | 把本机终端 terminfo 装到 ssh 主机，解决远程 ncurses 程序 `TERM` 无法初始化的报错 |

`gwtncd` 创建并进入工作树。通过 `gwtncd_register <函数名>` 注册本机信任的扩展。扩展接收新工作树的绝对路径，并在进入目录前运行。用 `gwtncd --no-sync` 跳过依赖初始化和扩展。Vease 的扩展只链接已有的 Chromium 用户缓存。

### 桌面粘合剂

| 脚本                           | 用途                                         |
| ------------------------------ | -------------------------------------------- |
| `fcitx-remote-osa`             | 用 osascript 切换 macOS 输入法              |
| `apple-music-playing`          | 获取 Apple Music 当前播放曲目               |
| `bing-wallpaper.sh`            | 下载必应每日壁纸                            |
| `trash-put`                    | 用 macOS `trash` 实现 `trash-put`           |
| `iterm2-{recv,send}-zmodem.sh` | 在 iTerm2 中使用 `rz` / `sz`                |

> 完整清单就是一句 `ls local/bin/`，每个脚本都短小、自解释。

## 安装

```bash
# 1. 前置依赖：zsh、Oh My Zsh 和 zsh-autosuggestions
brew install zsh                # 或：apt-get install zsh
sh -c "$(curl -fsSL https://raw.githubusercontent.com/ohmyzsh/ohmyzsh/master/tools/install.sh)"
git clone https://github.com/zsh-users/zsh-autosuggestions \
  "${ZSH_CUSTOM:-$HOME/.oh-my-zsh/custom}/plugins/zsh-autosuggestions"

# 2. 克隆
cd YOUR_REPO_PARENT_PATH
git clone https://github.com/alswl/.oOo. && cd .oOo.

# 3. 将跨平台 dotfiles 软链接进 $HOME
#    (.[!.]* 会跳过 . 和 ..；case 守卫会跳过仓库元数据和系统文件)
for f in .[!.]*; do
  case "$f" in .git|.gitignore|.DS_Store|.idea|.claude|.codex) continue ;; esac
  ln -sfn "$(pwd)/$f" "$HOME/$f"
done
[ -e "$HOME/.gitconfig" ] || cp "$(pwd)/_.gitconfig" "$HOME/.gitconfig"

# 4. 链接自用脚本
mkdir -p "$HOME/.local/bin" "$HOME/.local/etc"
ln -s "$(pwd)"/local/bin/* "$HOME/.local/bin/"
ln -s "$(pwd)"/local/etc/* "$HOME/.local/etc/"
```

运行 `local/bin/oOo-install` 安装 Codex 和 Claude 的全局规则。Codex 优先使用
`$CODEX_HOME/AGENTS.md`，默认为 `~/.codex/AGENTS.md`。Claude 使用
`~/.claude/CLAUDE.md`。安装脚本会保留已有的独立文件。

<details>
<summary><b>macOS 额外步骤</b></summary>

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
<summary><b>Linux 额外步骤</b></summary>

```bash
cd YOUR_REPO_PATH
for f in linux/.[!.]*; do
  ln -sfn "$(pwd)/$f" "$HOME/${f##*/}"
done
```

</details>

## xbar 菜单栏工具

[`mac/Library/Application Support/xbar/plugins/`](<mac/Library/Application Support/xbar/plugins/>)
中包含几个独立的 macOS 菜单栏工具。文件名中的 `5s`、`1m` 遵循 xbar
约定，表示插件的自动刷新间隔。

### `launch-agents.1m.sh`

分栏展示用户级（`~/Library/LaunchAgents`）与系统范围安装
（`/Library/LaunchAgents`）的任务，显示 launchd 状态，并支持启动、停止、重启、
启用、禁用和在 Finder 中定位。需要管理员权限的 `LaunchDaemons`
不在管理范围内。插件仅使用 macOS 自带的 `launchctl` 和 `plutil`。

### `local-relay.1m.sh`

开关本地 [GOST](https://github.com/ginuerzh/gost) HTTP 转发进程，并显示 PID、
运行时间、连接数和最新日志。默认将 `127.0.0.1:1234` 转发至
`127.0.0.1:1235`。

### `gost-claude.5s.sh`

开关带认证的 [GOST](https://github.com/ginuerzh/gost) TLS 代理，默认监听
`127.0.0.1:1236`，同时展示运行与连接状态；远端地址和凭证存放在独立的本地
环境文件中。

在仓库根目录安装 [xbar](https://xbarapp.com/) 和 GOST，然后链接插件：

```bash
brew install --cask xbar
brew install gost

local/bin/xbar-plugins-mgr.py sync
```

启用状态位于带注释的 TOML 文件
`mac/Library/Application Support/xbar/plugins.toml`。本机差异写在同目录的
`plugins.local.toml`（已 gitignore），按键覆盖，也可新增条目：

```toml
# plugins.local.toml — 仅本机生效
[plugins]
"gost-claude.5s.sh" = true
```

如需合并另一个 dotfiles 仓库声明的插件，使用其根目录作为额外的 `--repo` 参数；
`status` 查看链接状态，`-n` 预览同步结果。

```bash
local/bin/xbar-plugins-mgr.py sync --repo /path/to/dotfiles-extends-ali
local/bin/xbar-plugins-mgr.py status --repo /path/to/dotfiles-extends-ali
```

`gost-claude` 还需要在插件旁创建一份本地配置：

```bash
cp "$PLUGIN_SOURCE/gost-claude.env.template" "$PLUGIN_SOURCE/gost-claude.env"
chmod 600 "$PLUGIN_SOURCE/gost-claude.env"
```

在文件中填写 `GOST_USER`、`GOST_PASSWORD` 和 `GOST_REMOTE`。
两个 GOST 插件都可在各自 gitignore 的 `.env`（`gost-claude.env`、`local-relay.env`）
中设置 `AUTO_START=true`，菜单刷新时自动启动；手动 Stop 后暂停自启，直到再次手动 Start。
`gost-claude.env` 已被 gitignore，真实凭证不要提交到版本库。
`local-relay` 不需要 env 文件；只有要开启 `AUTO_START` 或改端口时，才把
`local-relay.env.template` 复制为 `local-relay.env`。

## Phoenix：macOS 平铺窗口管理

纯键盘驱动、使用 JavaScript 脚本化的窗口管理。详见博文
[*Windows management for hacker*](https://blog.alswl.com/2016/04/windows-management-for-hacker/)。

| 启动应用 | 窗口切换 | 移动窗口 |
| --- | --- | --- |
| ![](./mac/phoenix/_asserts/application-launch.gif) | ![](./mac/phoenix/_asserts/application-switch.gif) | ![](./mac/phoenix/_asserts/window.gif) |

## 相关项目

- [miv][] — Vim 配置
- [awesome][] — Awesome 窗口管理器配置

[.oOo.]: https://github.com/alswl/.oOo.
[awesome]: https://github.com/alswl/awesome
[miv]: https://github.com/alswl/miv
