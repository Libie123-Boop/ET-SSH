# ET-SSH

给 Android（arm64）用的 Magisk / KernelSU / APatch 模块：**EasyTier 无 TUN 组网 + Dropbear root SSH**，配一个网页控制台。
不依赖 FRP、不需要在手机上开监听端口；SSH 只监听手机回环 `127.0.0.1`，只允许公钥登录。

> 版本：模块 `v1.0.0`；EasyTier `v2.6.4`（官方 Magisk 包的 arm64 二进制）；Dropbear `2026.95`（自行交叉编译的静态 musl 二进制）。
> 状态：代码、脚本和 WebUI 已做静态检查与控制器逻辑测试，**还没有在真机上刷入/开机实测**。首次使用请按文末自检步骤走一遍。
> 仓库只放源码；预编译的 arm64 二进制和可刷入的 zip 以 Release 附件发布。

## 它怎么工作

```
电脑上的 EasyTier（TUN 或 port-forward）
        │  虚拟网络 10.144.144.0/24
        ▼
手机 EasyTier（no_tun = true，虚拟 IP 10.144.144.1:22）
        │  smoltcp 把到虚拟 IP:22 的连接转给本机回环同端口
        ▼
Dropbear  127.0.0.1:22   ← 只认 /data/adb/etssh/.ssh/authorized_keys
```

- 手机上 EasyTier 以 `--no-tun` 方式运行：不建 TUN、不接管系统路由；通过 EasyTier 进来到手机虚拟 IP 的 TCP 连接会被转到 `127.0.0.1` 的同端口。
- 所以 Dropbear 只绑 `127.0.0.1:<port>`，公网、局域网、别的 VPN 直接碰不到它；能进来的只有同一个 EasyTier 网络里的机器。
- `network_secret` 是这层网络的准入凭据。**请换成长随机串**，不要用默认占位符；能加入这个网络的人如果又拿到你的 SSH 私钥，就能拿到手机 root。
- 手机上不需要额外开端口：只有 EasyTier 的出站连接（默认 `tcp://0.0.0.0:11010` 和 `udp://0.0.0.0:11010`，以及到 peer 的连接）。

## 包内容

```
module.prop                    模块信息
META-INF/com/google/android/   Magisk 刷入 stub（standard update-binary）
customize.sh                   安装时：设权限、初始化 /data/adb/etssh
service.sh                     开机完成后启动
uninstall.sh                   停止进程、删除 /data/adb/etssh（含私钥/公钥配置/日志）
action.sh                      管理器里点「执行」时显示状态
scripts/etsshctl               唯一有 root 权限的控制器
webroot/index.html             单文件 WebUI（无外部脚本/字体/图片）
defaults/easytier.toml         首次启动播种的配置模板
system/etc/passwd              给 bionic 一个 home 为 /data/adb/etssh 的 root 条目
system/etc/shells              让 Dropbear 的 getusershell() 接受 /system/bin/sh
bin/easytier-core, easytier-cli
bin/dropbear, dropbearkey      静态 arm64
licenses/                      第三方许可文本
```

模块目录在运行时只读；所有可变数据都在 `/data/adb/etssh`：

```
config/easytier.toml      EasyTier 配置（0600）
config/ssh_port           SSH 端口，默认 22
.ssh/authorized_keys      允许登录的公钥（0600）
hostkeys/dropbear_ed25519_host_key   首次启动期间生成
run/*.pid                进程号
log/easytier.log, dropbear.log, service.log
```

升级/覆盖安装模块不会丢配置；卸载会清空 `/data/adb/etssh`。

## 安装

1. 支持 **aarch64（arm64）** 的 Android 设备，已 root（Magisk、KernelSU 或 APatch 任选）。32 位系统不要装，二进制无法运行。
2. 从 Releases 下载 `et-ssh-v1.0.0.zip`，在管理器里刷入，然后重启。
3. 打开模块 WebUI：
   - KernelSU / APatch：管理器内置 WebUI；
   - Magisk：原版 Magisk 没有模块 WebUI，需装能执行 `window.ksu.exec` 的宿主（如 KsuWebUIStandalone 或 WebUI X Portable），从那里打开本模块的网页。
4. 在 WebUI 里填三块内容：
   - **EasyTier**：`network_name`、`network_secret`（≥8 位强随机）、`ipv4`（手机的固定虚拟 IP，如 `10.144.144.1`，**不要带 /24**）、至少一个 `[[peer]] uri`（中继或已监听端口的电脑，如 `tcp://1.2.3.4:11010`）；保持 `dhcp = false` 和 `[flags] no_tun = true`。点保存，会校验并重启 EasyTier。
   - **SSH 公钥**：粘贴 OpenSSH 公钥（`ssh-ed25519 ...`、`ssh-rsa ...` 或 `ecdsa-sha2-nistp256/384/521 ...`，每行一把）。只认公钥，没有密码登录。保存后自动重启 Dropbear；清空全部公钥会停止 Dropbear。
   - **端口**（可选）：默认 22，范围 1–65535；保存后重启 Dropbear。
5. 电脑上装 EasyTier（同版本协议，建议同样用 v2.6.4），加入同一网络（`network_name`、`network_secret`、相同 peer；开启 TUN 并给电脑分配同网段虚拟 IP，如 `10.144.144.2/24`，或用官方支持的 port-forward 方式）。
6. 从电脑连：

```sh
ssh -p 22 root@10.144.144.1
# 端口改过就换成新端口
```

termcp 侧直接把这个地址当作普通 SSH 目标即可；手机端不需要跑 termcp-relay。

### WebUI 不可用时

用 adb 或终端（root）：

```sh
sh /data/adb/modules/etssh/scripts/etsshctl status
sh /data/adb/modules/etssh/scripts/etsshctl status-json
sh /data/adb/modules/etssh/scripts/etsshctl start
sh /data/adb/modules/etssh/scripts/etsshctl stop
sh /data/adb/modules/etssh/scripts/etsshctl restart
sh /data/adb/modules/etssh/scripts/etsshctl get-logs
```

修改文件（`config/easytier.toml`、`.ssh/authorized_keys`）后执行 `restart`。`easytier-core --version` 可看版本，`easytier-cli peer` 可看组网状态（需要 config 里 `rpc_portal` 可达，默认 `127.0.0.1:15888`）。

### 默认配置要点

首次启动播种的 `defaults/easytier.toml` 里：

```toml
instance_name = "etssh-phone"
dhcp = false
ipv4 = "10.144.144.1"

[network_identity]
network_name = "CHANGE_ME_NETWORK"
network_secret = "CHANGE_ME_SECRET"

[[peer]]
uri = "tcp://YOUR_RELAY:11010"

[flags]
no_tun = true
```

以上占位符会被控制器拒绝，所以**未配置前 EasyTier 不会启动，SSH 也不会启动**。EasyTier 随官方配置默认启用加密（`enable_encryption = true`）和 TCP/UDP 监听。

## 安全设计

- **没有密码认证**：Dropbear 以 `-s`（禁用密码登录）+ `-g`（禁止 root 密码登录）运行，只读 `.ssh/authorized_keys`。
- **SSH 只听回环**：`-p 127.0.0.1:<port>`；公网/局域网不可直连，必须经 EasyTier 虚拟 IP。
- **没有默认公钥**：公钥文件初始为空；为空时控制器直接跳过 Dropbear 启动。
- **命令注入面收窄**：WebUI 只调用固定子命令；配置与公钥先经浏览器 `UTF-8 → base64` 传给控制器，脚本只对 base64 做校验/解码，不把用户输入拼进 shell。页面的动态文本只用 `textContent`，不用 `innerHTML`。
- **数据权限**：数据目录 0700，配置/公钥/私钥 0600；模块文件安装后只读。
- **WebUI 权限说明**：WebUI 运行在一个能执行 root 命令的宿主容器里，页面通过 `window.ksu.exec` 调用控制器；这等于信任该宿主和模块本身。不要从来源不明的网页/宿主加载这份 HTML。
- **主机密钥**：首次启动 Dropbear 时用 `dropbearkey -t ed25519` 生成，存在数据目录；删除 `hostkeys/` 可在重启后重新生成（客户端会看到 host key 变化）。
- 没有在模块里打包 `sftp-server` / `scp`；纯 shell 登录可用。需要传文件可走 ssh `cat > 文件` 或后续加 SFTP（Dropbear 2026.95 已支持 `-P`/sftp-server，但需要额外二进制和 `-P` 路径配置）。

## 与旧模块相比改了什么

旧版 `sshserver-magisk` 用的是 2025.88 的 Dropbear，默认密码 `crdroid`、监听所有地址，WebUI 里还有把输入直接拼进 shell 命令和 `innerHTML` 的写法。ET-SSH 没有沿用它的脚本/页面/可执行文件（尤其没有 `tools/SshserverMagisk.exe`）：

- 重新实现控制器与 WebUI；
- 去掉密码登录和公网监听；
- 用 EasyTier no-tun 取代直接暴露端口；
- Dropbear 升到 2026.95 并重新静态编译。

## 已验证 / 未验证

已验证（Windows + BusyBox-w32 做的离线测试，不等同于安卓运行）：

- 所有 shell 脚本 `sh -n` 通过；WebUI 的 `<script>` 用 `node --check` 通过；页面不含 `innerHTML`/`eval`/`document.write`；
- 控制器 `init`、`status`、`status-json`、`save-port`（含 99999 拒绝）、`save-keys`（非法类型/短 blob 拒绝，合法 ed25519 条目保存并计数，清空后 SSH 停止）、`save-toml`（非法占位符拒绝；合法静态 IPv4/no_tun 配置接受并写入，状态显示 `et_configured=true`）均按预期；
- 二进制均为静态 ELF aarch64（见 `SHA256SUMS`），Dropbear/DP 版本由字符串确认；EasyTier 官方模块脚本与配置行为已阅读对照。

未验证（需要真机）：

- 真实 Android 上刷入/开机自动启动；EasyTier 与 Dropbear 进程存活检查、端口绑定、实际 SSH 登录；termcp 经虚拟 IP 接管。
- Magisk/KernelSU/APatch 三家实际 WebUI 宿主对 `window.ksu.exec` 的兼容性（页面已按官方常见回调与 Promise 两种返回形式适配，但仍需实机点一遍）。
- 手机在公共网络下，EasyTier 打洞/中继与 Android 省电策略的长期稳定性。
- 守护策略：目前只做「开机自动启动 + WebUI 手动重启」，没有崩溃自动拉起的守护进程；进程如果意外退出，需要手动 `restart` 或重启手机。

真机首次自检建议：

```sh
# 手机上（root shell）
sh /data/adb/modules/etssh/scripts/etsshctl status-json
ps -A | grep -E 'easytier-core|dropbear'
netstat -ltnp 2>/dev/null | grep -E ':22|11010|15888' || ss -ltnp
logcat -d | grep -iE 'etssh|dropbear|easytier' | tail -n 50
cat /data/adb/etssh/log/service.log
```

电脑上 `easytier-cli peer` 能看到手机；`ssh -vv -p 22 root@10.144.144.1` 能看到公钥认证与 shell。

## 故障排查

| 现象 | 检查 |
|---|---|
| WebUI 显示「需要能执行 root 命令的 WebUI 宿主」 | 用支持 WebUI 的管理器打开，不要用普通浏览器直接开这个 HTML 文件 |
| EasyTier 一直「已停止」 | `easytier.log`：多半是占位符没改、`no_tun` 不是 `true`、`ipv4` 带 `/24`，或 peer 不可达；用 `easytier-cli peer` 看 |
| 状态里 Dropbear 已停 | 公钥为空（`no_keys`），或端口被占用/权限错；看 `dropbear.log` |
| 电脑连不上 `虚拟IP:22` | 先确认电脑和手机在同一个 EasyTier 网络且互相 `peer` 可见；确认手机 `ipv4` 是静态值并设为 `no_tun = true`；确认 SSH 端口 |
| `Permission denied (publickey)` | 公钥格式是否 OpenSSH 一行；是否误贴了 `.pub` 之外带私钥的内容；`authorized_keys` 是否被清空 |
| 手机重启后没起来 | 看 `log/service.log`；确认 `sys.boot_completed` 正常、管理器允许模块服务运行、电池优化未杀 |

## 构建与交接

交接说明见 [HANDOVER.md](HANDOVER.md)；构建见 [BUILD.md](BUILD.md)。打包脚本：`python build.py`，按 `module/module.prop` 的版本生成 `dist/et-ssh-<version>.zip` 和 `SHA256SUMS`。仓库里的 `.github/workflows/release.yml` 会在推送 `v*` tag 时自动从源码构建可刷入的 zip，并把产物和 `SHA256SUMS` 发到 GitHub Release；`workflow_dispatch` 可手动构建产物。

## 第三方与许可

- [EasyTier](https://github.com/EasyTier/EasyTier) v2.6.4，LGPL-3.0；二进制取自官方 `Easytier-Magisk-v2.6.4.zip`（arm64），未修改。许可全文在 `module/licenses/EasyTier-LGPL-3.0.txt`。
- [Dropbear](https://github.com/mkj/dropbear) 2026.95 及 LibTomCrypt/LibTomMath；许可文本在 `module/licenses/`。本模块的 Dropbear 与 dropbearkey 由源码交叉编译，源码与构建步骤见 `BUILD.md`。
- 模块脚本、WebUI 与文档由阿岚为离别编写，MIT License（见 `LICENSE`）。
