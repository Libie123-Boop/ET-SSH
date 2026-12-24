# ET-SSH 交接文档

最后更新：2026-12-24

## 现状

- 仓库：<https://github.com/dafeiyuba/ET-SSH>（public，只放源码，不放二进制）
- 发布：<https://github.com/dafeiyuba/ET-SSH/releases/tag/v1.0.0>
  - `et-ssh-v1.0.0.zip`（可刷入模块包）
  - `SHA256SUMS`
- main 提交：`4dc3b6d`（清理历史后的根提交）
- 个人镜像：`Libie123-Boop/ET-SSH` 的 main 已同步为同一份纯源码；旧提交 `c245d55` 含二进制，已不在任何分支上。如不放心，可在确认后删除个人镜像仓库。
- 模块版本：`v1.0.0`
  - EasyTier `v2.6.4`（官方 Magisk 包里的 arm64 `easytier-core` / `easytier-cli`）
  - Dropbear `2026.95`（Zig 交叉编译的静态 musl `dropbear` / `dropbearkey`）
- 状态：脚本语法、WebUI 语法和控制器离线逻辑测试通过，**尚未在已 root 的真机上刷入/开机实测**。

## 它怎么工作

```
电脑上的 EasyTier（TUN 或 port-forward）
        │ 虚拟网络（默认 10.144.144.0/24）
        ▼
手机 EasyTier（no_tun = true，虚拟 IP 10.144.144.1）
        │ smoltcp：到虚拟 IP:22 的 TCP 连接转给 127.0.0.1:22
        ▼
Dropbear 仅监听 127.0.0.1:22  ← 只认 /data/adb/etssh/.ssh/authorized_keys
```

- 手机端 EasyTier 以 `no_tun = true` 运行，不建 TUN、不改系统路由。
- 进入手机虚拟 IP 的 TCP 连接会被 EasyTier 转到本机回环的同端口；所以 Dropbear 只绑 `127.0.0.1:<port>`，公网/局域网直连不到它。
- 手机不需要开入站端口；它向外连 EasyTier 网络（默认 TCP/UDP 11010）及 peer/中转节点。
- 中转节点只做 EasyTier 转发，不需要运行 SSH，也不需要 TUN 或虚拟 IP。

## 文件地图

```
module.prop                      模块信息
META-INF/com/google/android/     Magisk 刷入 stub
customize.sh / service.sh / uninstall.sh / action.sh
scripts/etsshctl                 唯一有 root 权限的控制器
webroot/index.html               单文件 WebUI（无外部资源）
defaults/easytier.toml           首次启动模板（占位符）
system/etc/passwd, shells        Dropbear 所需的系统文件覆盖
licenses/                        第三方许可
build.py                         打包并生成 SHA256SUMS
BUILD.md                         交叉编译 Dropbear、打包与离线验证步骤
```

运行时可变数据全在 `/data/adb/etssh`（0700），配置、公钥、私钥为 0600。升级模块不丢配置；卸载会清空该目录。

## 使用步骤

1. 在 Magisk / KernelSU / APatch 中刷入 Release 的 `et-ssh-v1.0.0.zip`，重启。
2. 打开模块 WebUI：
   - KernelSU / APatch：管理器内置 WebUI 入口；
   - Magisk：原版 Magisk 没有模块 WebUI，需要装支持 `window.ksu.exec` 的宿主（如 KsuWebUIStandalone 或 WebUI X Portable）。
3. 在 WebUI 中：
   - EasyTier：填 `network_name`、`network_secret`（换成随机值，不要用占位符）、手机固定虚拟 IP（如 `10.144.144.1`，**不带 `/24`**）、至少一个 peer URI（如 `tcp://中转:11010`）；保持 `dhcp = false`、`no_tun = true`。保存时会校验并重启 EasyTier。
   - SSH 公钥：粘贴 OpenSSH 公钥（每行一把）。只允许公钥登录，无密码登录；清空公钥会停止 Dropbear。
   - 端口：默认 22，可改 1–65535。
4. 电脑加入同一 EasyTier 网络（network name/secret/peer 一致；TUN 配同网段虚拟 IP，或用 port-forward）。
5. 从电脑：`ssh -p <端口> root@<手机虚拟IP>`。termcp 可直接把它当普通 SSH 目标。

配置模板在 `module/defaults/easytier.toml`。占位符未改时控制器拒绝启动 EasyTier 与 SSH。

### 命令行应急

```sh
sh /data/adb/modules/etssh/scripts/etsshctl status
sh /data/adb/modules/etssh/scripts/etsshctl status-json
sh /data/adb/modules/etssh/scripts/etsshctl start
sh /data/adb/modules/etssh/scripts/etsshctl stop
sh /data/adb/modules/etssh/scripts/etsshctl restart
sh /data/adb/modules/etssh/scripts/etsshctl get-logs
```

## 已验证 / 未验证

已验证（Windows + BusyBox-w32 离线逻辑测试，不等同于 Android 运行）：

- 所有 shell 脚本 `sh -n` 通过；WebUI 的 `<script>` 通过 `node --check`；页面不含 `innerHTML` / `eval` / `document.write`。
- 控制器 `init`、`status`、`status-json`、`save-port`、`save-keys`、`save-toml` 的校验与状态输出符合预期。
- 二进制为静态 aarch64 ELF；Dropbear 版本字符串为 2026.95；EasyTier 二进制取自官方 v2.6.4 包。

未验证（需要真机）：

- 在 Magisk / KernelSU / APatch 真机刷入、开机自启、进程存活与实际 SSH 登录。
- 三家管理器的 WebUI 宿主对 `window.ksu.exec` 的实际兼容。
- 公共网络下的穿透/中转稳定性与 Android 省电策略。
- 目前只有开机自启 + 手动重启，没有崩溃自动拉起的守护进程。

真机首次自检建议：

```sh
sh /data/adb/modules/etssh/scripts/etsshctl status-json
ps -A | grep -E 'easytier-core|dropbear'
netstat -ltnp 2>/dev/null | grep -E ':22|11010|15888' || ss -ltnp
cat /data/adb/etssh/log/service.log
```

电脑上 `easytier-cli peer` 能看见手机、`ssh -vv -p 22 root@<手机虚拟IP>` 能看到公钥认证和 shell 才算通过。

## 构建与发布

- 二进制不进 Git：`module/bin/`、`module/SHA256SUMS`、`dist/` 都在 `.gitignore`。
- 需要重新打包时，把 Release 里的二进制（或自行按 `BUILD.md` 编译的 Dropbear 和 EasyTier 官方 arm64 二进制）放进 `module/bin/`，然后 `python build.py`，生成 `dist/et-ssh-v1.0.0.zip` 与 `dist/SHA256SUMS`。
- 发版时把 zip 和 SHA256SUMS 上传到 GitHub Release，不要把二进制提交回 main。
- 清理后的纯源码仓库没有 `module/bin/`；从 git clone 出来的目录直接跑 `python build.py` 会提示缺少必需文件，这是预期行为。

## 安全提醒与已知限制

- `network_secret` 等同于这一层网络的准入凭据，必须强随机，不写入仓库/文档。
- `authorized_keys` 只放公钥；私钥和 GitHub 密码不进入仓库、交接文档或公开日志。
- 没有打包 `sftp-server` / `scp`，纯 shell 登录可用；需要 SFTP 要后续加二进制并配置 `-P`。
- WebUI 运行在能执行 root 命令的宿主里，不要从来源不明的页面或宿主加载它。
- 主机密钥首次启动生成在 `/data/adb/etssh/hostkeys/`；删除后重启会重新生成，客户端会提示 host key 变化。
- EasyTier 固定 v2.6.4（与官方 Magisk 包一致）；`backrise/EasyTier` 的 `feature/sshd` 是另一条 Rust 内置 sshd 的实验线，不在本模块里。

## 运维与未完成事项

- 首尔中转由离别这边的运维管理；服务器地址、访问密钥、网络密钥不在公开仓库中，交接时单独交接。
- 待办：真机刷入验证（最高优先）；按需加 SFTP；按需加进程守护/自启重试；真机通过后再考虑发 v1.0.1。

---

接手人只需要：仓库的 push 权限、服务器与 EasyTier 网络的单独交接信息、以及一台已 root 的 arm64 Android 真机。
