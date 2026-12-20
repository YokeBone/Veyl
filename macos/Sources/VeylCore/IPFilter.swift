import Foundation
import Darwin

public enum IPFilter {
    private static let allowedRelaySuffixes = ["discord.com", "discordapp.net"]
    private static let validHostRegex = try! NSRegularExpression(
        pattern: "^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)*$"
    )

    public static func isIPv4(_ host: String) -> Bool {
        var addr = in_addr()
        return host.withCString { inet_pton(AF_INET, $0, &addr) == 1 }
    }

    public static func validateHostname(_ host: String) throws -> String {
        // Unicode scalars: Swift treats "\r\n" as one Character, so contains("\r") misses CRLF.
        if host.unicodeScalars.contains(where: { $0.value < 0x20 || $0.value == 0x7F }) {
            throw NSError(domain: "Veyl.IPFilter", code: 1, userInfo: [NSLocalizedDescriptionKey: "Control characters in hostname"])
        }
        var cleaned = host.trimmingCharacters(in: .whitespaces).lowercased()
        while cleaned.hasSuffix(".") {
            cleaned.removeLast()
        }
        guard !cleaned.isEmpty, cleaned.count <= 253 else {
            throw NSError(domain: "Veyl.IPFilter", code: 2, userInfo: [NSLocalizedDescriptionKey: "Invalid hostname length"])
        }
        if isIPv4(cleaned) {
            return cleaned
        }
        let range = NSRange(location: 0, length: cleaned.utf16.count)
        guard validHostRegex.firstMatch(in: cleaned, options: [], range: range) != nil else {
            throw NSError(domain: "Veyl.IPFilter", code: 3, userInfo: [NSLocalizedDescriptionKey: "Invalid hostname characters"])
        }
        return cleaned
    }

    public static func isAllowedRelayHost(_ host: String) -> Bool {
        guard let clean = try? validateHostname(host), !isIPv4(clean) else {
            return false
        }
        for suffix in allowedRelaySuffixes {
            if clean == suffix || clean.hasSuffix("." + suffix) {
                return true
            }
        }
        return false
    }

    /// Blocks loopback, link-local (169.254.x.x metadata), private RFC1918, unspecified, multicast, and reserved IPs.
    public static func isBlockedDestinationIP(_ ip: String) -> Bool {
        var v4 = in_addr()
        if ip.withCString({ inet_pton(AF_INET, $0, &v4) == 1 }) {
            let addr = UInt32(bigEndian: v4.s_addr)
            let b0 = (addr >> 24) & 0xFF
            let b1 = (addr >> 16) & 0xFF
            // 0.0.0.0/8 (unspecified)
            if b0 == 0 { return true }
            // 10.0.0.0/8 (private)
            if b0 == 10 { return true }
            // 100.64.0.0/10 (CGNAT)
            if b0 == 100 && (b1 >= 64 && b1 <= 127) { return true }
            // 127.0.0.0/8 (loopback)
            if b0 == 127 { return true }
            // 169.254.0.0/16 (link-local / cloud metadata)
            if b0 == 169 && b1 == 254 { return true }
            // 172.16.0.0/12 (private)
            if b0 == 172 && (b1 >= 16 && b1 <= 31) { return true }
            // 192.168.0.0/16 (private)
            if b0 == 192 && b1 == 168 { return true }
            // 224.0.0.0/4 (multicast) & 240.0.0.0/4 (reserved)
            if b0 >= 224 { return true }
            return false
        }

        var v6 = in6_addr()
        if ip.withCString({ inet_pton(AF_INET6, $0, &v6) == 1 }) {
            let bytes = withUnsafeBytes(of: &v6) { Array($0) }
            // :: (unspecified) or ::1 (loopback)
            if bytes[0..<15].allSatisfy({ $0 == 0 }) && (bytes[15] == 0 || bytes[15] == 1) {
                return true
            }
            // fe80::/10 (link-local)
            if bytes[0] == 0xFE && (bytes[1] & 0xC0) == 0x80 { return true }
            // fc00::/7 (unique local)
            if (bytes[0] & 0xFE) == 0xFC { return true }
            // ff00::/8 (multicast)
            if bytes[0] == 0xFF { return true }
            return false
        }

        // Unparseable IP is blocked by default
        return true
    }
}
