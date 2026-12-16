# easytier-build —— 自编带 wss 的 EasyTier v2.2.0（mips）

> 只编 **EasyTier 内核单文件**，不改、不重刷 OpenWrt 固件。
> 目标：给 64MB 内存的 AR9331 盒子（mips 大端）一个原生支持 `wss://et.nana0.asia:443` 的内核。

## 一、为什么需要这个目录

- 盒子上的官方 v2.2.0 内核是 `--no-default-features --features mips` 编出来的；
  `mips = [aes-gcm, mimalloc, wireguard, tun, smoltcp, socks5]`，**不含 websocket**。
- 源码里 `ws | wss` 协议分支带 `#[cfg(feature = "websocket")]`，没开时 `--peers wss://...`
  直接落到 `Invalid Url`，这就是盒子上实测报错的原因。
- 所以只需把官方构建命令改成 `--features "mips websocket"`，其余版本/依赖完全不动。
  预计体积 3.x MB（仍远小于 v2.4.5 的 4.57MB、v2.6.4 的 6.5MB），内存余量保得住。

## 二、目录内容

```
easytier-build/
├─ .github/workflows/build-easytier.yml   # GitHub Actions：编 mips + websocket
├─ README.md
└─ product/                               # （跑完把 Actions 产物放这里，再推盒子）
```

## 三、怎么跑（GitHub Actions）

本机没有 Rust / Docker，走 GitHub 云端编，**不需要改固件仓库**。二选一：

### 方式 A（推荐）：新建一个空仓库

1. GitHub 新建仓库，例如 `easytier-build`（public / private 均可，里面没有密钥）。
2. 把本目录内容推到仓库根目录（`.github/` 要在最外层）。
3. 仓库 → Actions → `Build-EasyTier-v2.2.0-mips-websocket` → **Run workflow**。
4. 首次约 10~20 分钟（编译 build-std 与依赖）；之后有缓存会快一些。
5. 跑完在该次运行底部 **Artifacts** 下载 `easytier-core-v2.2.0-mips-ws.zip`，
   解压后得到 `easytier-core` 和 `easytier-core.sha256`，放到本目录 `product/` 下。

### 方式 B：复用现有私有仓库 `openwrt-wm151rm`

把 `build-easytier.yml` 放到仓库根目录的 `.github/workflows/` 下（会多出一个 workflow），
push 后手动触发即可。注意不能把整个 `easytier-build/` 目录塞进去，因为 GitHub 只认仓库根目录的
`.github/workflows/`。

> 不需要给我账号或 token；你自己 push + 点运行即可。如果希望我代推，需要本机有可用的 GitHub
> 凭据和仓库地址。

## 四、拿到内核后怎么上盒子（先测再换）

盒子 SSH：`root@192.168.3.109`（家里）或 `root@172.30.1.144`（办公网段），密码 `12345678`，
主机指纹 `SHA256:jKiP3DerWLe5xP9KYANdxhF/9B04n4Omxifjs4JSc6U`。

1. 把 `product/easytier-core` 推到盒子 `/tmp/easytier-core`，核对 sha256 一致。
2. 停掉旧服务，用**新内核**临时起一个测试实例：
   `--peers wss://et.nana0.asia:443`（必要时先传一份 `/etc/easytier.conf` 里的网络名/密钥/虚拟 IP）。
   检查：
   - 进程存活，`/proc/net/tcp` 有到 443 的 ESTABLISHED；
   - `ping 10.126.126.1` / `.11` 通；
   - `free -m` 看剩余内存（目标仍有十几 MB 余量）。
3. 测试通过后，才把盒子 `/usr/bin/easytier-run` 的 `--peers` 加上
   `wss://et.nana0.asia:443`（之前回滚过的改动），并重启 `/etc/init.d/easytier`。
4. 回滚：盒子 `/tmp/easytier-core` 换回官方 `easytier-core-2.2.0-mips`（离线包在
   `D:\Project\Openwrt\easytier\`），`easytier-run` 还原备份即可。

## 五、还得解决“重启后从哪下新内核”

盒子 8MB flash 放不下内核，开机会在 `easytier-run` 里联网下到 `/tmp`。
现在下的是官方 v2.2.0（不带 wss）。所以自编内核最终要有一个盒子能访问的固定地址，例如：

- 家里 NAS 上挂静态文件（局域网直链最快、不依赖外网，文档里原本就列为待办）；
- 或公开可直链下载的 Release 资产 / 自有反代。

地址定好后改 `easytier-run` 的 `fetch()` 下载列表（优先该地址，失败回退官方源），
否则断电重启后 websocket 能力会丢。

## 六、当前状态

- [x] 构建 workflow 已写好（`features = "mips websocket"`，含 websocket 字符串校验 / UPX / sha256）
- [ ] 推到 GitHub 跑出首个产物
- [ ] 盒子实测 wss 入网与内存占用
- [ ] 落盘到固定下载地址并更新 `easytier-run`
