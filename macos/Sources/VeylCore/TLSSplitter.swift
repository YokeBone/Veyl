import Foundation

public enum TLSSplitStrategy: String, CaseIterable, Sendable {
    case sniSplit = "sni_split"
    case multiRecord = "multi_record"
    case hybridSplit = "hybrid_split"
}

public enum TLSSplitter {
    public static let handshakeRecordType: UInt8 = 0x16

    /// Finds the midpoint byte offset of the SNI hostname inside a TLS ClientHello handshake payload.
    public static func findSNIOffset(payload: Data, hintHost: String? = nil) -> Int? {
        if let hint = hintHost?.trimmingCharacters(in: .whitespaces).lowercased(), !hint.isEmpty,
           let needle = hint.data(using: .ascii) {
            let lowerPayload = Data(payload.map { ($0 >= 65 && $0 <= 90) ? ($0 + 32) : $0 })
            if let range = lowerPayload.range(of: needle) {
                return range.lowerBound + max(1, needle.count / 2)
            }
        }

        // Fallback: parse TLS ClientHello binary structure to locate SNI extension (0x0000)
        let bytes = [UInt8](payload)
        guard bytes.count >= 43, bytes[0] == 0x01 else { return nil }
        var pos = 4 + 2 + 32 // handshake header(4) + legacy_version(2) + random(32)
        guard pos < bytes.count else { return nil }
        let sidLen = Int(bytes[pos])
        pos += 1 + sidLen
        guard pos + 2 <= bytes.count else { return nil }
        let csLen = (Int(bytes[pos]) << 8) | Int(bytes[pos + 1])
        pos += 2 + csLen
        guard pos < bytes.count else { return nil }
        let compLen = Int(bytes[pos])
        pos += 1 + compLen
        guard pos + 2 <= bytes.count else { return nil }
        let extLenTotal = (Int(bytes[pos]) << 8) | Int(bytes[pos + 1])
        let extEnd = min(pos + 2 + extLenTotal, bytes.count)
        pos += 2

        while pos + 4 <= extEnd {
            let extType = (Int(bytes[pos]) << 8) | Int(bytes[pos + 1])
            let extLen = (Int(bytes[pos + 2]) << 8) | Int(bytes[pos + 3])
            pos += 4
            if extType == 0x0000 && extLen >= 5 && pos + extLen <= bytes.count {
                let nameLen = (Int(bytes[pos + 3]) << 8) | Int(bytes[pos + 4])
                let nameStart = pos + 5
                if nameStart + nameLen <= bytes.count && nameLen >= 2 {
                    return nameStart + (nameLen / 2)
                }
            }
            pos += extLen
        }
        return nil
    }

    /// Splits a single TLS Handshake record (0x16) into RFC 8446-compliant multiple TLS records.
    /// Non-TLS payloads are returned untouched.
    public static func splitRecord(
        _ record: Data,
        strategy: TLSSplitStrategy = .sniSplit,
        hintHost: String? = nil
    ) -> [Data] {
        guard record.count >= 6, record[record.startIndex] == handshakeRecordType else {
            return [record]
        }

        let b0 = record.startIndex
        let recVer = record[(b0 + 1)..<(b0 + 3)]
        let recLen = (Int(record[b0 + 3]) << 8) | Int(record[b0 + 4])
        guard 5 + recLen <= record.count else {
            return [record]
        }

        let payload = Data(record[(b0 + 5)..<(b0 + 5 + recLen)])
        let trailing = Data(record[(b0 + 5 + recLen)..<record.endIndex])
        guard payload.count >= 4 else {
            return [record]
        }

        func makeFrame(_ slice: Data) -> Data {
            var frame = Data(capacity: 5 + slice.count)
            frame.append(handshakeRecordType)
            frame.append(recVer)
            frame.append(UInt8((slice.count >> 8) & 0xFF))
            frame.append(UInt8(slice.count & 0xFF))
            frame.append(slice)
            return frame
        }

        var frames: [Data] = []
        switch strategy {
        case .multiRecord:
            let step = 4
            var i = 0
            while i < payload.count {
                let end = min(i + step, payload.count)
                frames.append(makeFrame(payload[i..<end]))
                i = end
            }
        case .hybridSplit:
            let rawCut = findSNIOffset(payload: payload, hintHost: hintHost) ?? min(24, payload.count / 2)
            let cut = max(1, min(payload.count - 1, rawCut))
            let r1 = makeFrame(payload[0..<cut])
            let r2 = makeFrame(payload[cut..<payload.count])
            frames.append(r1.prefix(2))
            frames.append(r1.dropFirst(2))
            frames.append(r2.prefix(2))
            frames.append(r2.dropFirst(2))
        case .sniSplit:
            let rawCut = findSNIOffset(payload: payload, hintHost: hintHost) ?? min(24, payload.count / 2)
            let cut = max(1, min(payload.count - 1, rawCut))
            frames.append(makeFrame(payload[0..<cut]))
            frames.append(makeFrame(payload[cut..<payload.count]))
        }

        if !trailing.isEmpty {
            frames.append(trailing)
        }
        return frames
    }
}
