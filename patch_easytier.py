#!/usr/bin/env python3
"""给 EasyTier v2.2.0 打最小补丁，使其在 AR9331 盒子上能经 Cloudflare wss 入网。

在 checkout 出来的 EasyTier 源码根目录执行（默认 et）：
    python3 patch_easytier.py et

补丁内容：
1. connector/manual.rs : 重连单次超时 1s -> 20s（AR9331 TLS 握手常 >1s；v2.6.4 已改 20s）
2. tunnel/insecure_tls.rs : enable_sni = false -> true（v2.2.0 刻意关了 SNI）
3. tunnel/websocket.rs : TLS ServerName 从「目标 IP」改为「URL 域名」，
   否则不给 Cloudflare 发 SNI，CF 边缘直接 handshake_failure（v2.6.4 同样修复）
"""
import sys
from pathlib import Path


def replace_once(path: Path, old: str, new: str) -> None:
    src = path.read_text(encoding="utf-8")
    cnt = src.count(old)
    if cnt != 1:
        raise SystemExit(f"[patch] {path}: expected 1 occurrence, found {cnt}\n---\n{old}\n---")
    path.write_text(src.replace(old, new), encoding="utf-8")
    print(f"[patch] ok: {path.name}")


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "et")
    src = root / "easytier" / "src"

    replace_once(
        src / "connector" / "manual.rs",
        "std::time::Duration::from_secs(1),",
        "std::time::Duration::from_secs(20),",
    )

    replace_once(
        src / "tunnel" / "insecure_tls.rs",
        "    config.enable_sni = false;\n",
        "    config.enable_sni = true;\n",
    )

    ws = src / "tunnel" / "websocket.rs"
    replace_once(
        ws,
        "        let socket_addr = SocketAddr::from_url(addr.clone(), ip_version)?;\n"
        "        let host = socket_addr.ip();\n"
        "        let stream = tcp_socket.connect(socket_addr).await?;\n",
        "        let socket_addr = SocketAddr::from_url(addr.clone(), ip_version)?;\n"
        '        let sni = addr.domain().unwrap_or("localhost").to_string();\n'
        "        let stream = tcp_socket.connect(socket_addr).await?;\n",
    )
    replace_once(
        ws,
        "            let stream = tls_conn\n"
        "                .connect(host.to_string().try_into().unwrap(), stream)\n"
        "                .await?;\n",
        "            let server_name = rustls::pki_types::ServerName::try_from(sni)\n"
        '                .map_err(|_| TunnelError::InvalidProtocol("Invalid SNI".to_string()))?;\n'
        "            let stream = tls_conn.connect(server_name, stream).await?;\n",
    )
    print("[patch] all patches applied")


if __name__ == "__main__":
    main()
