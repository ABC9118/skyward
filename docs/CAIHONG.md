# caihong（OnePlus Pad Pro / OPD2404 / SM8650）

这个 fork 把 Skyward 移植到一加平板 Pro（ColorOS 17 / Android 17）。上游是 GPL-3.0，
本分支的改动同样按 GPL-3.0 分发。

## 与上游的差异

| 项 | 上游 | 本分支 | 原因 |
|---|---|---|---|
| 设备配置 | `devices/*.toml` | `devices-local/caihong.toml` | 这份配置没有 `[stock]`，放进 `devices/` 会让 `build.yml` 在取原厂包那步失败 |
| stock 来源 | 厂商完整包（`.zip`） | `stock-base` release 上的本地镜像 | ColorOS 是 `payload.bin`，打包器读不了 |
| 构建 | `.github/workflows/build.yml` | 另加 `.github/workflows/caihong.yml` | 上游流程一个字没动，`git pull upstream` 无冲突 |
| 宿主机依赖 | NDK + cargo-ndk | 再加 `lz4` | caihong 的 ramdisk 是 LZ4 legacy，重新编码要外部 `lz4` |

## 底座版本

产物的底座是原厂 recovery 分区，不是固定不变的东西。改底座等于改产物的 ramdisk。

| 日期 | 哈希 | 说明 |
|---|---|---|
| 2026-11-14 | `4ef8e113…73f72` | ColorOS 17 初版，旧 Skyward 基于此构建 |
| 2026-12-06 | `40ebbb55…c0a48` | ColorOS 更新后的当前版本，本分支现在用它 |

换版本时在 `devices-local/caihong.stock.sha256` 里加一行，旧行保留注释。

### AVB footer 的位置

容易搞错的一点：AVB footer 占最后 **64** 字节，布局是 `AVBf`(4) + 版本(4) + 保留(4) +
原镜像大小(8) + vbmeta 偏移(8) + vbmeta 长度(8) + **保留零字节(28)**。

所以一个合法的 stock 分区，**最末尾 4 字节是 `0x00000000`，不是 `AVBf`**。
`AVBf` 在 `size - 64` 处。`skyward-pack` 的 `partition_size()` 就是 seek 到 `size-64` 读 4 字节。

### 目前是假设、没在真机上重验的

底座换代后，下面三条是从 11-14 那版继承下来的推断：

1. ramdisk 仍是 LZ4 legacy（`0x184C2102`），重新编码时调宿主的 `lz4`；
2. ramdisk 仍自带 `system/lib64/libsysutils.so` 与 `libcap.so`，所以 `[logd]` 保持留空；
   若缺，logd 起不来且只写 kmsg，日志会整个丢；
3. 底座里没有 `skyward/` 目录（若有，说明 dump 的是 Skyward，不能用）。

第 1、3 条每次构建都会在日志里被实际确认（`Say what the base holds` 步骤）。

## 第一次构建前必须做

原厂 recovery 镜像只有设备上有，所以手动放一次：

1. 建一个 **tag 为 `stock-base`** 的 release（`gh release download` 按 tag 名解析）；
2. 把原厂 recovery 分区全镜像作为附件上传（文件名任意，以 `.img` 结尾）；
3. 校对哈希，必须等于 `devices-local/caihong.stock.sha256` 里的任一行：

```sh
sha256sum coloros_recovery_a.img
# 当前底座：40ebbb5521af472a945a504e85877ebad6633df8baa1e8e4da9bcedf52fc0a48
```

换过系统版本就要重新取一次，并同步改这个文件。

## 构建与刷入

Actions → Build caihong → Run workflow。产物是 `skyward-<sha7>-caihong-ColorOS-17.zip`，
解开后是整分区镜像。

```sh
adb shell getprop ro.boot.slot_suffix        # 空 = 不分槽，_a / _b = 分槽
adb reboot bootloader
fastboot flash recovery_a skyward-xxxx-caihong-ColorOS-17.img   # 换成实际槽
fastboot reboot recovery
```

回滚：把之前 `dd` 出来的原厂 recovery 镜像刷回同一分区。

## Linux 分区挂载（自动）

`devices-local/caihong.toml` 末尾有一个 `[[service]]`，开机时执行：

```sh
mkdir -p /mnt/linux && mount -t ext4 -o rw,noatime,nodev /dev/block/by-name/linux /mnt/linux || true
```

文件管理器按绝对路径浏览，顶栏第一个胶囊是「根目录」，所以路径是：
**根目录 → mnt → linux**。终端页和 `adb shell` 里直接 `cd /mnt/linux` 也行。

### 为什么是 rw，不是 ro

Linux 上次没正常关机时 ext4 有未回放的 journal，**`-o ro` 会直接拒绝挂载**（needs recovery）。
所以这里给 rw，让 journal 回放能跑完。从 recovery 挂是安全的（Linux 没在跑）；
唯一不能做的是**和 Android 同时挂同一个分区**。

如果只想看不让写，改成 `-o ro,noload`——但它是跳过 journal 的，看到的是不一致的旧状态，
不建议常用。

### 如果看不到

| 现象 | 原因 | 处理 |
|---|---|---|
| 文件管理器里没有 mnt | 挂载失败 | `adb shell mount \| grep linux`，失败就手动跑上面那条命令看报什么 |
| 显示 `No such file or directory` | 分区名不对 | `ls /dev/block/by-name/` 找实际名字，改 toml |
| sh 找不到 | ramdisk 里没有 `/system/bin/sh` | 改成两个服务直调 `/system/bin/mkdir` 和 `/system/bin/mount` |

注意：`/data` 未解密前，**不能从文件管理器往 /data 里拷东西**（那是密文）。
Linux 分区里的文件用 `adb pull /mnt/linux/...` 拉出来。

## 已验证 / 未验证

已在这台机器上验证：启动、分区、WiFi（`rfkill` + `qca_cld3_kiwi_v2`，
`fs_ready=1` 后约 12 秒出 `wlan0`）、ADB root shell。

未打通：**/data 解密**、**格式化**、**触摸**、**振动**。

### 触摸

`[modules] load` 为空是故意的。触摸驱动 `oplus_bsp_tp_nt36532_noflash` 的
`ts_panel_notifier_callback` 同步跑在 DRM commit 路径里，panel-on 之后约 20–50 ms
内核静默挂死。先保证系统能起（无触摸、adb 可用）。
本机没有 `/sys/class/touch/`，节点在 `/proc/touchpanel/` 下。

### 振动

不要加 `[haptics]`。`lra_frequency_hz` 读出来恒为 `EINVAL(22)`，`Haptics::open()`
硬失败会让 recovery 每 5 秒被 init 重拉一次，表现为黑屏加微闪。

### 关于 adb 免授权

不是配置项。`skyward-pack` 在 `Cmd::Recovery` 里硬写追加
`ro.secure=0 / ro.adb.secure=0 / ro.debuggable=1`，没有命令行开关。

## /data 解密：下一步

链路是「KeyMint 解开 metadata 上的 dm-default-key → 挂 /data → Gatekeeper/Weaver
校验凭据 → 解每用户 fscrypt key」。本分支已把 `metadata` 加进 `[partitions] mounted`。

另一个从打包器源码看来的线索：它会把 `ro.build.version.release`、
`ro.build.version.security_patch`、`ro.vendor.build.security_patch` 从 `prop.default` 里删掉，
注释说手机的安全服务靠这三个属性判断“安全世界在跑哪个版本”，版本对不上，
已装系统做出来的密钥会被拒。它们由 recovery 在挂上已安装系统之后补齐。
→ **如果系统分区没挂上，这三个属性就是空的，密钥校验会失败。**

进 recovery 后按顺序核：

```sh
mount | grep -E '/mnt/system|persist|metadata'
grep -E 'ro\.build\.version\.release|security_patch' /prop.default
ls /metadata/weaver
ls -l /dev/qseecom
ps -A | grep -E 'qseecomd|keymint|keymaster|gatekeeper|weaver|vold'
```

注意：解密和**格式化**同时坏，大概率是同一个上游原因（`vold` 没起来或 fstab 没读到），
不是两个 bug。

## 已知风险

- 现有那版是基于**改过的源码**编的（wlan 的 `LD_LIBRARY_PATH` 把 SYST 目录后置，
  避开缺 `sk_dup` 的 `libcrypto`）。上游 0.5.1 里这个顺序大概率还是旧的。
  如果新版 WiFi 起不来、`wpa_supplicant` 报 `CANNOT LINK`，先查这里。
- 系统 OTA 会重刷 recovery 分区，Skyward 就没了。
- 本分支的 ADB 是无授权 root shell：插上线的人就是 root。
