import struct

TLS_HANDSHAKE_TYPE = 0x16


def find_sni_offset(payload: bytes, hint_host: str | None = None) -> int | None:
    """Locate the SNI hostname midpoint inside a TLS ClientHello handshake payload."""
    if hint_host:
        needle = hint_host.strip().lower().encode("ascii", errors="ignore")
        if needle:
            idx = payload.lower().find(needle)
            if idx >= 0:
                return idx + max(1, len(needle) // 2)

    try:
        if len(payload) < 43 or payload[0] != 0x01:
            return None
        pos = 4 + 2 + 32
        if pos >= len(payload):
            return None
        pos += 1 + payload[pos]
        if pos + 2 > len(payload):
            return None
        pos += 2 + struct.unpack("!H", payload[pos : pos + 2])[0]
        if pos >= len(payload):
            return None
        pos += 1 + payload[pos]
        if pos + 2 > len(payload):
            return None
        ext_end = pos + 2 + struct.unpack("!H", payload[pos : pos + 2])[0]
        pos += 2
        while pos + 4 <= min(ext_end, len(payload)):
            ext_type, ext_len = struct.unpack("!HH", payload[pos : pos + 4])
            pos += 4
            if ext_type == 0x0000 and ext_len >= 5 and pos + ext_len <= len(payload):
                name_len = struct.unpack("!H", payload[pos + 3 : pos + 5])[0]
                name_start = pos + 5
                if name_start + name_len <= len(payload) and name_len >= 2:
                    return name_start + (name_len // 2)
            pos += ext_len
    except Exception:
        return None
    return None


def split_tls_record(
    record: bytes,
    strategy: str = "sni_split",
    hint_host: str | None = None,
) -> list[bytes]:
    """Split a single TLS Handshake record (0x16) into RFC-compliant multiple TLS records."""
    if len(record) < 6 or record[0] != TLS_HANDSHAKE_TYPE:
        return [record]

    rec_ver = record[1:3]
    rec_len = struct.unpack("!H", record[3:5])[0]
    if 5 + rec_len > len(record):
        return [record]

    payload = record[5 : 5 + rec_len]
    trailing = record[5 + rec_len :]
    if len(payload) < 4:
        return [record]

    header_prefix = bytes([TLS_HANDSHAKE_TYPE]) + rec_ver
    frames: list[bytes] = []

    if strategy == "multi_record":
        step = 4
        for i in range(0, len(payload), step):
            part = payload[i : i + step]
            frames.append(header_prefix + struct.pack("!H", len(part)) + part)
    elif strategy == "hybrid_split":
        cut = find_sni_offset(payload, hint_host) or min(24, len(payload) // 2)
        cut = max(1, min(len(payload) - 1, cut))
        r1 = header_prefix + struct.pack("!H", cut) + payload[:cut]
        r2 = header_prefix + struct.pack("!H", len(payload) - cut) + payload[cut:]
        frames.extend([r1[:2], r1[2:], r2[:2], r2[2:]])
    else:
        cut = find_sni_offset(payload, hint_host) or min(24, len(payload) // 2)
        cut = max(1, min(len(payload) - 1, cut))
        r1 = header_prefix + struct.pack("!H", cut) + payload[:cut]
        r2 = header_prefix + struct.pack("!H", len(payload) - cut) + payload[cut:]
        frames.extend([r1, r2])

    if trailing:
        frames.append(trailing)
    return frames
