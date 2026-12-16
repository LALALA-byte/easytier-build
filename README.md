# easytier-build —— 自编带 wss 的 EasyTier v2.2.0（mips）

> 只编 **EasyTier 内核单文件**，不改、不重刷 OpenWrt 固件。
> 目标：给 64MB 内存的 AR9331 盒子（mips 大端）一个原生支持 `wss://et.nana0.asia:443` 的内核。

## 一、为什么需要这个

- 盒子上的官方 v2.2.0 内核是 `--no-default-features --features mips` 编出来的；
  `mips = [aes-gcm, mimalloc, wireguard, tun, smoltcp, socks5]`，**不含 websocket**，
  遇到 `--peers wss://...` 会直接报 `Invalid Url` 退出。
- 只需把构建参数改成 `--features "mips websocket"`，并给 v2.2.0 打 3 处小补丁才能过 Cloudflare：
  1. `connector/manual.rs`：重连超时 1s → 20s（AR9331 上 TLS 握手常超过 1s）；
  2. `tunnel/insecure_tls.rs`：`enable_sni = false` → `true`；
  3. `tunnel/websocket.rs`：TLS `ServerName` 用 URL 域名而不是目标 IP（否则 CF 回 `HandshakeFailure`）。
- 补丁脚本见 `patch_easytier.py`，workflow 会自动调用。

## 二、目录内容

```
easytier-build/
├─ .github/workflows/build-easytier.yml   # GitHub Actions：编 mips + websocket 并上传产物
├─ patch_easytier.py                      # 给 EasyTier v2.2.0 打 wss/SNI/超时补丁
└─ README.md
```

## 三、产物与下载

- Release：`v2.2.0-mips-ws`
  - `https://github.com/LALALA-byte/easytier-build/releases/download/v2.2.0-mips-ws/easytier-core`
  - `https://github.com/LALALA-byte/easytier-build/releases/download/v2.2.0-mips-ws/easytier-core.sha256`
- sha256：`87d672e527ae74415babd4635043c45eb0e8fdaeaa97ac06f7c52ffe6264ea99`
- 文件大小：`3511340` 字节（UPX 压缩后的 musl static mips 大端 ELF）。

重新构建：Actions → `Build-EasyTier-v2.2.0-mips-websocket` → Run workflow；
成功后从 Artifacts 取 `easytier-core` 与 `easytier-core.sha256`，更新本仓库 Release 资产及
盒子 `/etc/easytier.conf` 里的 `ET_CORE_SHA256`。

## 四、盒子部署方式

盒子 `/tmp` 是内存盘，8MB flash 放不下内核，每次开机由 `/usr/bin/easytier-run` 重新下载：

1. 优先按 `ET_CORE_URL`（默认就是上面的公开 Release 资产）经 gh-proxy.com / ghfast.top /
   ghproxy.net / GitHub 直连依次尝试下载自编内核，并校验 `ET_CORE_SHA256`；
2. 自编内核就绪时，`--peers` 同时传 TXT 解析出的 TCP peer 与 `ET_PEER_WSS`（`wss://et.nana0.asia:443`）；
3. 自编内核下载/校验失败时回退官方 v2.2.0 zip，并且**不传 wss peer**，保证盒子不会失联。

## 五、回滚

恢复备份的 `/usr/bin/easytier-run` 与 `/etc/easytier.conf`，重启 `/etc/init.d/easytier` 即可回到
只走 TXT 解析 TCP peer 的官方内核方案。
