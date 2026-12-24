# 构建说明（ET-SSH v1.0.0）

目标：不依赖私有工具链，在 Windows 上用 Zig 交叉编译静态 arm64 的 Dropbear；EasyTier 直接使用官方 release 的 arm64 二进制。

仓库不保存二进制文件。要重新打包，需先把 Dropbear 和 EasyTier 的 arm64 二进制按下面的说明准备好，放进本地 `module/bin/`；预编译产物见 Releases。

## 1. 版本与来源

| 组件 | 版本 | 来源 | 产物 |
|---|---|---|---|
| EasyTier | v2.6.4（2026-05-12） | GitHub `EasyTier/EasyTier` release asset `Easytier-Magisk-v2.6.4.zip` | `easytier-core`（5,910,252 B）、`easytier-cli`（2,421,856 B） |
| Dropbear | 2026.95 | GitHub `mkj/dropbear` tag `DROPBEAR_2026.95` | `dropbear`（611,944 B）、`dropbearkey`（446,264 B） |
| Zig | 0.16 开发版（`pyzig` 提供） | pip `ziglang`（或官方 zig 包） | 交叉编译器 |

`.text` 文件都在 `module/bin/`；最终哈希见构建产物 `SHA256SUMS`。

## 2. 准备交叉编译器（Windows）

Zig 官方下载页：<https://ziglang.org/download/>。也可以用 Python 包：

```sh
python -m pip install ziglang
```

在 `et-ssh/_tools/` 里放四个包装器（`.exe` 或 `.cmd`，从 Git Bash / BusyBox sh 构造时放无扩展名的可执行脚本也可以）：`aarch64-linux-musl-cc`、`aarch64-linux-musl-ar`、`aarch64-linux-musl-ranlib`、`aarch64-linux-musl-strip`。核心是：

```sh
# cc 包装器
exec "<zig>" cc -target aarch64-linux-musl "$@"
# ar / ranlib / strip 由 zig cc 实现，或由同目录的 llvm-ar/llvm-ranlib/llvm-strip 充当
```

用 BusyBox-w32 的 `sh`、`make`（`_tools/make`）可以在这台 Windows 上直接跑 autotools；`make` 需要 `busybox64.exe` 在工作目录搜索路径里充当 `sh`、`sed` 等。构建时设置 `TMP`/`TMPDIR` 指向一个短路径可写的目录（如 `_tools/tmp`），否则 autoconf 的临时路径可能过长。

## 3. 编译 Dropbear 2026.95

```sh
zig fetch --save-exact https://github.com/mkj/dropbear/archive/refs/tags/DROPBEAR_2026.95.tar.gz
# 解压后进入 dropbear-DROPBEAR_2026.95
./configure --host=aarch64-linux-musl --build=x86_64-pc-linux-gnu \
  CC=aarch64-linux-musl-cc AR=aarch64-linux-musl-ar \
  RANLIB=aarch64-linux-musl-ranlib STRIP=aarch64-linux-musl-strip \
  --prefix=/data/adb/etssh \
  --disable-zlib --disable-pam --disable-shadow --disable-lastlog \
  --disable-utmp --disable-utmpx --disable-wtmp --disable-wtmpx \
  --disable-loginfunc --disable-pututline --disable-pututxline \
  --enable-static --disable-werror
PATH="$PWD/../_tools/busybox:../_tools:$PATH" make -j4 prog mult
# 去掉符号并缩小体积（重新链接即可；不要用 zig objcopy --strip-all，它当前会产出空文件）
PATH="$PWD/../_tools/busybox:../_tools:$PATH" make LDFLAGS='-s' prog mult
cp dropbear dropbearkey ../module/bin/
```

说明：

- 不生成 `localoptions.h`，使用 `src/default_options.h` 默认：`DROPBEAR_ED25519=1`、`DROPBEAR_SVR_PUBKEY_AUTH=1`、`DROPBEAR_SVR_PASSWORD_AUTH=1`（运行时由 `-s -g` 关闭）；`DROPBEAR_SFTPSERVER=1` 但模块没有安装 `sftp-server`，不提供 SFTP 子系统。
- 产物应为静态 ELF aarch64，且没有 `PT_INTERP`/`PT_DYNAMIC`。用 `file`/`readelf` 或 Python 解析 ELF program headers 验证。
- 生成的主机密钥使用 Ed25519，符号/功能由 `dropbearkey -t ed25519` 的字符串可见。

## 4. 放入 EasyTier 官方二进制

从 `Easytier-Magisk-v2.6.4.zip` 中取 `easytier-core`、`easytier-cli`（arm64 版）放入 `module/bin/`。来源记录在 README 和 `module/licenses/EasyTier-LGPL-3.0.txt`。

## 5. 打包

```sh
cd et-ssh
python build.py
```

`build.py` 从 `module/module.prop` 的 `version=` 读取版本号，把 `module/` 下所有文件放在 zip 根目录（Magisk/KernelSU 标准模块结构），按白名单设置可执行位：`bin/*`、`scripts/etsshctl`、`*.sh` 为 0755，其余 0644；输出：

- `dist/et-ssh-<version>.zip`（当前为 `dist/et-ssh-v1.0.0.zip`）
- `dist/SHA256SUMS`（包内每个文件的 sha256，加 zip 自身的 sha256）
- `module/SHA256SUMS`（随包附带的二进制/脚本哈希清单）

只打包 `module/` 里的运行时文件，不包含 `_tools/`、`_testdata/`、`_dropbear_src/`、`_ref_*`。

### GitHub Actions 自动构建与发布

仓库自带 `.github/workflows/release.yml`，不需要把二进制提交进仓库：

1. 在 Ubuntu runner 上安装 `ziglang`，用 `python3 -m ziglang cc -target aarch64-linux-musl` 交叉编译 Dropbear 2026.95（`dropbear`、`dropbearkey`）。
2. 下载官方 `EasyTier v2.6.4` 的 `Easytier-Magisk-v2.6.4.zip`，取 `easytier-core`、`easytier-cli`。
3. 把两个组件放进被 `.gitignore` 忽略的 `module/bin/`，执行 `python3 build.py` 生成可刷入的模块 zip 和 `SHA256SUMS`。
4. 每次构建都可从 Actions Artifacts 下载；推送形如 `v1.0.1` 的 tag 时，工作流要求 tag 与 `module/module.prop` 的 `version=` 一致，并自动创建/更新对应 GitHub Release，上传 `et-ssh-<version>.zip` 与 `SHA256SUMS`。`workflow_dispatch` 只构建并上传 artifact，不发布 Release。

发新版本：改 `module/module.prop` 的 `version=`（通常同时加 `versionCode`）并提交，然后推送同名 tag，例如：

```sh
git tag v1.0.1
git push org v1.0.1
```

注意：CI 只验证能构建出 flashable zip；真机刷入和开机行为仍需按 README 的自检步骤确认。

## 6. 本机离线验证

Windows 上用 BusyBox-w32 对控制器做逻辑测试（不能替代真机）：

```powershell
$env:PATH = "<ws>\et-ssh\_tools\busybox;<ws>\et-ssh\_tools;$env:PATH"
$env:ETSSH_MODULE_DIR = "<ws>\et-ssh\module"
$env:ETSSH_DATA_DIR = "<ws>\et-ssh\_testdata"
$env:ETSSH_BUSYBOX = "<ws>\et-ssh\_tools\busybox\busybox64.exe"
& "$env:ETSSH_BUSYBOX" sh "<ws>\et-ssh\module\scripts\etsshctl" init
& "$env:ETSSH_BUSYBOX" sh "<ws>\et-ssh\module\scripts\etsshctl" status-json
```

注意：Windows 的 BusyBox 把没有 `.exe` 后缀的文件视为不可执行，所以在 Windows 上 `start`/`restart` 会报「缺少可执行的 easytier-core / dropbear」；这是测试环境限制，不是 Android 上的行为。`save-toml` 会写入配置并随后启动失败（退出码 1），但 `et_configured=true` 与 `virtual_ip` 可验证。真机以 Magisk `customize.sh` 的 `chmod 0755` 为准。
