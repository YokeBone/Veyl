import Foundation
import Darwin

private struct DoHResponse: Decodable {
    struct Answer: Decodable {
        let type: Int?
        let TTL: Int?
        let data: String?
    }
    let Answer: [Answer]?
}

/// Thread-safe encrypted DNS-over-HTTPS resolver using literal IPs (bypasses system/ISP DNS and system proxy).
public final class DoHResolver: @unchecked Sendable {
    private static let fallbackIPs: [String: String] = [
        "discord.com": "162.159.135.232",
        "gateway.discord.gg": "162.159.130.234",
        "cdn.discordapp.com": "162.159.129.233",
        "media.discordapp.net": "162.159.130.232",
        "images-ext-1.discordapp.net": "162.159.129.232",
        "images-ext-2.discordapp.net": "162.159.130.232",
        "updates.discord.com": "162.159.138.232",
        "stable.dl2.discordapp.net": "34.126.226.51"
    ]

    private static let endpoints: [String] = [
        "https://1.1.1.1/dns-query?name=%@&type=A",
        "https://8.8.8.8/resolve?name=%@&type=A"
    ]

    private let lock = NSLock()
    private var cache: [String: (ip: String, expiresAt: Date)] = [:]
    private let session: URLSession

    public init(timeout: TimeInterval = 4.0) {
        let cfg = URLSessionConfiguration.ephemeral
        cfg.timeoutIntervalForRequest = timeout
        cfg.timeoutIntervalForResource = timeout
        // Never route DoH queries through macOS system proxy (prevents infinite proxy loop!)
        cfg.connectionProxyDictionary = [:]
        self.session = URLSession(configuration: cfg)
    }

    public func resolveSync(_ rawHost: String) throws -> String {
        let host = try IPFilter.validateHostname(rawHost)
        if IPFilter.isIPv4(host) {
            return host
        }

        let now = Date()
        lock.lock()
        if let entry = cache[host], entry.expiresAt > now {
            lock.unlock()
            return entry.ip
        }
        lock.unlock()

        let encoded = host.addingPercentEncoding(withAllowedCharacters: .urlQueryAllowed) ?? host
        for template in Self.endpoints {
            let urlStr = String(format: template, encoded)
            guard let url = URL(string: urlStr) else { continue }
            var req = URLRequest(url: url)
            req.setValue("application/dns-json", forHTTPHeaderField: "accept")

            let sem = DispatchSemaphore(value: 0)
            var resultIP: String?
            var resultTTL: Int = 300

            let task = session.dataTask(with: req) { data, _, _ in
                defer { sem.signal() }
                guard let data = data, data.count <= 65536,
                      let decoded = try? JSONDecoder().decode(DoHResponse.self, from: data),
                      let answers = decoded.Answer else { return }
                for ans in answers {
                    if ans.type == 1, let ip = ans.data?.trimmingCharacters(in: .whitespaces), IPFilter.isIPv4(ip) {
                        resultIP = ip
                        resultTTL = max(60, min(3600, ans.TTL ?? 300))
                        break
                    }
                }
            }
            task.resume()
            _ = sem.wait(timeout: .now() + 4.5)

            if let ip = resultIP {
                lock.lock()
                cache[host] = (ip, Date().addingTimeInterval(TimeInterval(resultTTL)))
                lock.unlock()
                return ip
            }
        }

        if let fb = Self.fallbackIPs[host] {
            return fb
        }

        // Last-resort OS resolution
        var hints = addrinfo(
            ai_flags: 0,
            ai_family: AF_INET,
            ai_socktype: SOCK_STREAM,
            ai_protocol: 0,
            ai_addrlen: 0,
            ai_canonname: nil,
            ai_addr: nil,
            ai_next: nil
        )
        var res: UnsafeMutablePointer<addrinfo>?
        let rc = getaddrinfo(host, nil, &hints, &res)
        if rc == 0, let first = res {
            defer { freeaddrinfo(res) }
            if let sa = first.pointee.ai_addr {
                var sin = sa.withMemoryRebound(to: sockaddr_in.self, capacity: 1) { $0.pointee }
                var buf = [CChar](repeating: 0, count: Int(INET_ADDRSTRLEN))
                if inet_ntop(AF_INET, &sin.sin_addr, &buf, socklen_t(INET_ADDRSTRLEN)) != nil {
                    let ip = String(cString: buf)
                    lock.lock()
                    cache[host] = (ip, Date().addingTimeInterval(60))
                    lock.unlock()
                    return ip
                }
            }
        }

        throw NSError(domain: "Veyl.DoH", code: 404, userInfo: [NSLocalizedDescriptionKey: "Could not resolve \(host)"])
    }
}
