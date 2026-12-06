import asyncio
import re
import socket
import ssl
import struct
from typing import Callable
from urllib.parse import urlsplit

from .doh_resolver import DoHResolver
from .tls_splitter import TLS_HANDSHAKE_TYPE, split_tls_record

STRATEGIES = ("sni_split", "multi_record", "hybrid_split")
DL_URL_RE = re.compile(rb"https://([a-zA-Z0-9.-]+\.(?:discord\.com|discordapp\.net))/")


def _set_nodelay(writer: asyncio.StreamWriter):
    sock = writer.get_extra_info("socket")
    if sock is not None:
        try:
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        except OSError:
            pass


def probe_best_strategy(
    resolver: DoHResolver,
    test_host: str = "discord.com",
    timeout: float = 3.5,
) -> str:
    """Auto-detect which TLS record splitting strategy bypasses the current ISP's DPI."""
    try:
        ip = resolver.resolve(test_host)
    except Exception:
        return "sni_split"

    ctx = ssl.create_default_context()
    ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    for strategy in STRATEGIES:
        s = None
        try:
            in_bio, out_bio = ssl.MemoryBIO(), ssl.MemoryBIO()
            sslobj = ctx.wrap_bio(in_bio, out_bio, server_hostname=test_host)
            try:
                sslobj.do_handshake()
            except ssl.SSLWantReadError:
                pass
            ch = out_bio.read()
            frames = split_tls_record(ch, strategy=strategy, hint_host=test_host)

            s = socket.create_connection((ip, 443), timeout=timeout)
            s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            for frame in frames:
                s.sendall(frame)
            resp = s.recv(512)
            if resp and resp[0] == TLS_HANDSHAKE_TYPE:
                return strategy
        except Exception:
            continue
        finally:
            if s is not None:
                try:
                    s.close()
                except OSError:
                    pass
    return "sni_split"


def _fetch_tls13_split_sync(
    resolver: DoHResolver,
    strategy: str,
    method: str,
    host: str,
    path: str,
    extra_headers: list[tuple[str, str]],
    timeout: float = 15.0,
) -> tuple[bytes, bytes]:
    ip = resolver.resolve(host)
    ctx = ssl.create_default_context()
    ctx.minimum_version = ssl.TLSVersion.TLSv1_3

    in_bio, out_bio = ssl.MemoryBIO(), ssl.MemoryBIO()
    sslobj = ctx.wrap_bio(in_bio, out_bio, server_hostname=host)
    try:
        sslobj.do_handshake()
    except ssl.SSLWantReadError:
        pass
    ch = out_bio.read()
    frames = split_tls_record(ch, strategy=strategy, hint_host=host)

    s = socket.create_connection((ip, 443), timeout=timeout)
    try:
        s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        s.settimeout(timeout)
        for frame in frames:
            s.sendall(frame)

        while True:
            chunk = s.recv(8192)
            if not chunk:
                raise ConnectionError("EOF during TLS 1.3 handshake")
            in_bio.write(chunk)
            try:
                sslobj.do_handshake()
                out = out_bio.read()
                if out:
                    s.sendall(out)
                break
            except ssl.SSLWantReadError:
                out = out_bio.read()
                if out:
                    s.sendall(out)

        hdr_lines = [
            f"{method} {path} HTTP/1.1",
            f"Host: {host}",
            "Connection: close",
            "Accept-Encoding: identity",
        ]
        skip = {"host", "connection", "accept-encoding", "proxy-connection"}
        for k, v in extra_headers:
            if k.lower() not in skip:
                hdr_lines.append(f"{k}: {v}")
        req_bytes = ("\r\n".join(hdr_lines) + "\r\n\r\n").encode("latin1")
        sslobj.write(req_bytes)
        out = out_bio.read()
        if out:
            s.sendall(out)

        plain = bytearray()
        while True:
            try:
                data = sslobj.read(65536)
                if not data:
                    break
                plain.extend(data)
            except ssl.SSLWantReadError:
                raw = s.recv(65536)
                if not raw:
                    break
                in_bio.write(raw)
            except ssl.SSLZeroReturnError:
                break
    finally:
        try:
            s.close()
        except OSError:
            pass

    sep = plain.find(b"\r\n\r\n")
    if sep < 0:
        raise ConnectionError("Malformed HTTP response from upstream")
    raw_headers = bytes(plain[:sep])
    body = bytes(plain[sep + 4 :])

    if b"transfer-encoding: chunked" in raw_headers.lower():
        decoded = bytearray()
        pos = 0
        while pos < len(body):
            eol = body.find(b"\r\n", pos)
            if eol < 0:
                break
            size_hex = body[pos:eol].split(b";", 1)[0].strip()
            if not size_hex:
                break
            size = int(size_hex, 16)
            pos = eol + 2
            if size == 0:
                break
            decoded.extend(body[pos : pos + size])
            pos += size + 2
        body = bytes(decoded)

    return raw_headers, body


class UnifiedZeroVPNProxy:
    """
    Single-port userspace proxy supporting:
      - SOCKS5 (auto-detected when first byte == 0x05)
      - HTTP CONNECT & plain HTTP proxy
      - Local TLS 1.3 updater relay (/__updates__/ and /__dl__/)
    All outbound connections use encrypted DoH + RFC-compliant TLS Record Splitting.
    """

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 18080,
        strategy: str = "sni_split",
        resolver: DoHResolver | None = None,
        on_event: Callable[[str], None] | None = None,
    ):
        self.host = host
        self.port = port
        self.strategy = strategy
        self.resolver = resolver or DoHResolver()
        self.on_event = on_event
        self._server: asyncio.AbstractServer | None = None
        self.active_connections = 0
        self.total_connections = 0

    def _emit(self, msg: str):
        if self.on_event:
            try:
                self.on_event(msg)
            except Exception:
                pass

    async def start(self) -> int:
        try:
            self._server = await asyncio.start_server(
                self._handle_client, self.host, self.port
            )
        except OSError:
            self._server = await asyncio.start_server(
                self._handle_client, self.host, 0
            )
        self.port = self._server.sockets[0].getsockname()[1]
        return self.port

    async def stop(self):
        if self._server is not None:
            self._server.close()
            self._server = None

    @staticmethod
    async def _pipe(src: asyncio.StreamReader, dst: asyncio.StreamWriter):
        try:
            while True:
                data = await src.read(65536)
                if not data:
                    break
                dst.write(data)
                await dst.drain()
        except Exception:
            pass
        finally:
            try:
                dst.close()
            except Exception:
                pass

    async def _forward_first_tls_then_pipe(
        self,
        c_reader: asyncio.StreamReader,
        r_writer: asyncio.StreamWriter,
        target_host: str,
    ):
        try:
            first = await asyncio.wait_for(c_reader.read(16384), timeout=15)
            if not first:
                r_writer.close()
                return

            if len(first) >= 5 and first[0] == TLS_HANDSHAKE_TYPE:
                rec_len = struct.unpack("!H", first[3:5])[0]
                needed = 5 + rec_len
                if needed <= 16384:
                    while len(first) < needed:
                        more = await asyncio.wait_for(
                            c_reader.read(needed - len(first)), timeout=5
                        )
                        if not more:
                            break
                        first += more

                frames = split_tls_record(
                    first, strategy=self.strategy, hint_host=target_host
                )
                for frame in frames:
                    r_writer.write(frame)
                    await r_writer.drain()
            else:
                r_writer.write(first)
                await r_writer.drain()

            await self._pipe(c_reader, r_writer)
        except Exception:
            try:
                r_writer.close()
            except Exception:
                pass

    async def _handle_socks5(
        self, c_reader: asyncio.StreamReader, c_writer: asyncio.StreamWriter
    ):
        r_writer: asyncio.StreamWriter | None = None
        try:
            # First byte (0x05) was already consumed; read nmethods
            nmethods = (await asyncio.wait_for(c_reader.readexactly(1), timeout=5))[0]
            await asyncio.wait_for(c_reader.readexactly(nmethods), timeout=5)
            # Reply: version 5, no auth (0x00)
            c_writer.write(b"\x05\x00")
            await c_writer.drain()

            hdr = await asyncio.wait_for(c_reader.readexactly(4), timeout=10)
            ver, cmd, _, atyp = hdr
            if ver != 5 or cmd != 1:
                c_writer.write(b"\x05\x07\x00\x01\x00\x00\x00\x00\x00\x00")
                await c_writer.drain()
                return

            if atyp == 1:  # IPv4
                raw_ip = await c_reader.readexactly(4)
                host = socket.inet_ntoa(raw_ip)
            elif atyp == 3:  # Domain
                ln = (await c_reader.readexactly(1))[0]
                host = (await c_reader.readexactly(ln)).decode("utf-8", errors="ignore")
            elif atyp == 4:  # IPv6
                raw_ip = await c_reader.readexactly(16)
                host = socket.inet_ntop(socket.AF_INET6, raw_ip)
            else:
                c_writer.write(b"\x05\x08\x00\x01\x00\x00\x00\x00\x00\x00")
                await c_writer.drain()
                return

            port = struct.unpack("!H", await c_reader.readexactly(2))[0]
            ip = await asyncio.to_thread(self.resolver.resolve, host)
            r_reader, r_writer = await asyncio.wait_for(
                asyncio.open_connection(ip, port), timeout=10
            )
            _set_nodelay(r_writer)
            self._emit(f"SOCKS5 -> {host}:{port} ({ip})")

            c_writer.write(b"\x05\x00\x00\x01\x00\x00\x00\x00\x00\x00")
            await c_writer.drain()

            await asyncio.gather(
                self._forward_first_tls_then_pipe(c_reader, r_writer, host),
                self._pipe(r_reader, c_writer),
            )
        except Exception:
            try:
                c_writer.write(b"\x05\x05\x00\x01\x00\x00\x00\x00\x00\x00")
                await c_writer.drain()
            except Exception:
                pass
        finally:
            if r_writer is not None:
                try:
                    r_writer.close()
                except Exception:
                    pass

    async def _handle_tls13_relay(
        self,
        c_writer: asyncio.StreamWriter,
        method: str,
        upstream_host: str,
        upstream_path: str,
        raw_req: bytes,
        rewrite_manifest_urls: bool,
    ):
        extra_headers: list[tuple[str, str]] = []
        for line in raw_req.split(b"\r\n")[1:]:
            if b":" in line:
                k, v = line.decode("latin1").split(":", 1)
                extra_headers.append((k.strip(), v.strip()))

        raw_headers, body = await asyncio.to_thread(
            _fetch_tls13_split_sync,
            self.resolver,
            self.strategy,
            method,
            upstream_host,
            upstream_path,
            extra_headers,
        )

        if rewrite_manifest_urls and body:
            prefix = f"http://{self.host}:{self.port}/__dl__/".encode("ascii")
            body = DL_URL_RE.sub(lambda m: prefix + m.group(1) + b"/", body)

        hdr_lines = raw_headers.split(b"\r\n")
        out_headers = [hdr_lines[0]]
        for h in hdr_lines[1:]:
            low = h.lower()
            if low.startswith((b"transfer-encoding:", b"content-length:", b"connection:")):
                continue
            out_headers.append(h)
        out_headers.append(f"Content-Length: {len(body)}".encode("ascii"))
        out_headers.append(b"Connection: close")

        c_writer.write(b"\r\n".join(out_headers) + b"\r\n\r\n" + body)
        await c_writer.drain()
        self._emit(f"TLS1.3 Relay -> {upstream_host}{upstream_path[:48]}")

    async def _handle_http(
        self,
        first_byte: bytes,
        c_reader: asyncio.StreamReader,
        c_writer: asyncio.StreamWriter,
    ):
        r_writer: asyncio.StreamWriter | None = None
        try:
            rest_hdr = await asyncio.wait_for(c_reader.readuntil(b"\r\n\r\n"), timeout=10)
            raw = first_byte + rest_hdr
            first_line = raw.split(b"\r\n", 1)[0].decode("latin1")
            parts = first_line.split()
            if len(parts) < 2:
                return

            method, target = parts[0].upper(), parts[1]

            if method == "CONNECT":
                if ":" in target:
                    host, port_s = target.rsplit(":", 1)
                    port = int(port_s)
                else:
                    host, port = target, 443

                ip = await asyncio.to_thread(self.resolver.resolve, host)
                r_reader, r_writer = await asyncio.wait_for(
                    asyncio.open_connection(ip, port), timeout=10
                )
                _set_nodelay(r_writer)
                self._emit(f"HTTPS -> {host}:{port} ({ip})")

                c_writer.write(b"HTTP/1.1 200 Connection Established\r\n\r\n")
                await c_writer.drain()

                await asyncio.gather(
                    self._forward_first_tls_then_pipe(c_reader, r_writer, host),
                    self._pipe(r_reader, c_writer),
                )
                return

            u = urlsplit(target)
            req_path = u.path or "/"
            if u.query:
                req_path += "?" + u.query

            if req_path.startswith("/__updates__/"):
                upstream_path = "/" + req_path[len("/__updates__/") :]
                await self._handle_tls13_relay(
                    c_writer,
                    method,
                    "updates.discord.com",
                    upstream_path,
                    raw,
                    rewrite_manifest_urls=True,
                )
                return

            if req_path.startswith("/__dl__/"):
                rest_path = req_path[len("/__dl__/") :]
                if "/" in rest_path:
                    up_host, up_rest = rest_path.split("/", 1)
                    await self._handle_tls13_relay(
                        c_writer,
                        method,
                        up_host,
                        "/" + up_rest,
                        raw,
                        rewrite_manifest_urls=False,
                    )
                    return

            host = u.hostname
            if not host:
                return
            port = u.port or 80
            ip = await asyncio.to_thread(self.resolver.resolve, host)
            r_reader, r_writer = await asyncio.wait_for(
                asyncio.open_connection(ip, port), timeout=10
            )
            _set_nodelay(r_writer)
            self._emit(f"HTTP -> {host}:{port} ({ip})")

            rest = raw.split(b"\r\n", 1)[1]
            r_writer.write(f"{method} {req_path} HTTP/1.1\r\n".encode("latin1") + rest)
            await r_writer.drain()

            await asyncio.gather(
                self._pipe(c_reader, r_writer),
                self._pipe(r_reader, c_writer),
            )
        except Exception:
            try:
                c_writer.write(b"HTTP/1.1 502 Bad Gateway\r\n\r\n")
                await c_writer.drain()
            except Exception:
                pass
        finally:
            if r_writer is not None:
                try:
                    r_writer.close()
                except Exception:
                    pass

    async def _handle_client(
        self, c_reader: asyncio.StreamReader, c_writer: asyncio.StreamWriter
    ):
        _set_nodelay(c_writer)
        self.active_connections += 1
        self.total_connections += 1
        try:
            first_byte = await asyncio.wait_for(c_reader.readexactly(1), timeout=10)
            if first_byte == b"\x05":
                await self._handle_socks5(c_reader, c_writer)
            else:
                await self._handle_http(first_byte, c_reader, c_writer)
        except Exception:
            pass
        finally:
            self.active_connections = max(0, self.active_connections - 1)
            try:
                c_writer.close()
            except Exception:
                pass
