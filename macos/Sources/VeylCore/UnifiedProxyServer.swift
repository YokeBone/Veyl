import Foundation
import Darwin

/// Hardened native macOS single-port proxy supporting HTTP CONNECT + SOCKS5
/// with encrypted DoH, RFC 8446 TLS record splitting, TCP_NODELAY + 5ms fragment separation,
/// SSRF/non-public IP blocking, and bounded concurrent connections.
public final class UnifiedProxyServer: @unchecked Sendable {
    public let host: String
    public private(set) var port: UInt16
    public var strategy: TLSSplitStrategy
    public let resolver: DoHResolver
    public var onEvent: ((String) -> Void)?

    private var listenFD: Int32 = -1
    private var running = false
    private let stateLock = NSLock()
    private let connSemaphore = DispatchSemaphore(value: 256)
    private let acceptQueue = DispatchQueue(label: "com.yokebone.veyl.accept", qos: .userInitiated)
    private let workerQueue = DispatchQueue(label: "com.yokebone.veyl.worker", qos: .userInitiated, attributes: .concurrent)

    private static let splitDelayUsec: useconds_t = 5_000 // 5ms prevents TCP coalescing

    public init(
        host: String = "127.0.0.1",
        port: UInt16 = 18080,
        strategy: TLSSplitStrategy = .sniSplit,
        resolver: DoHResolver = DoHResolver(),
        onEvent: ((String) -> Void)? = nil
    ) {
        self.host = host
        self.port = port
        self.strategy = strategy
        self.resolver = resolver
        self.onEvent = onEvent
    }

    public func start() throws -> UInt16 {
        stateLock.lock()
        defer { stateLock.unlock() }
        if running { return port }

        let fd = socket(AF_INET, SOCK_STREAM, 0)
        guard fd >= 0 else {
            throw NSError(domain: "Veyl.Proxy", code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "socket() failed"])
        }
        var one: Int32 = 1
        setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &one, socklen_t(MemoryLayout<Int32>.size))
        setsockopt(fd, SOL_SOCKET, SO_NOSIGPIPE, &one, socklen_t(MemoryLayout<Int32>.size))

        func tryBind(targetPort: UInt16) -> Bool {
            var addr = sockaddr_in()
            addr.sin_len = UInt8(MemoryLayout<sockaddr_in>.size)
            addr.sin_family = sa_family_t(AF_INET)
            addr.sin_port = targetPort.bigEndian
            _ = host.withCString { inet_pton(AF_INET, $0, &addr.sin_addr) }
            return withUnsafePointer(to: &addr) {
                $0.withMemoryRebound(to: sockaddr.self, capacity: 1) {
                    Darwin.bind(fd, $0, socklen_t(MemoryLayout<sockaddr_in>.size)) == 0
                }
            }
        }

        if !tryBind(targetPort: port) {
            guard tryBind(targetPort: 0) else {
                Darwin.close(fd)
                throw NSError(domain: "Veyl.Proxy", code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "bind() failed"])
            }
        }

        guard Darwin.listen(fd, 128) == 0 else {
            Darwin.close(fd)
            throw NSError(domain: "Veyl.Proxy", code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "listen() failed"])
        }

        var boundAddr = sockaddr_in()
        var addrLen = socklen_t(MemoryLayout<sockaddr_in>.size)
        _ = withUnsafeMutablePointer(to: &boundAddr) {
            $0.withMemoryRebound(to: sockaddr.self, capacity: 1) {
                getsockname(fd, $0, &addrLen)
            }
        }
        self.port = UInt16(bigEndian: boundAddr.sin_port)
        self.listenFD = fd
        self.running = true

        acceptQueue.async { [weak self] in
            self?.acceptLoop(listenFD: fd)
        }
        return self.port
    }

    public func stop() {
        stateLock.lock()
        let fd = listenFD
        listenFD = -1
        running = false
        stateLock.unlock()

        if fd >= 0 {
            Darwin.shutdown(fd, SHUT_RDWR)
            Darwin.close(fd)
        }
    }

    private func isRunning() -> Bool {
        stateLock.lock()
        defer { stateLock.unlock() }
        return running
    }

    private func acceptLoop(listenFD: Int32) {
        while isRunning() {
            var clientAddr = sockaddr_in()
            var len = socklen_t(MemoryLayout<sockaddr_in>.size)
            let clientFD = withUnsafeMutablePointer(to: &clientAddr) {
                $0.withMemoryRebound(to: sockaddr.self, capacity: 1) {
                    Darwin.accept(listenFD, $0, &len)
                }
            }
            if clientFD < 0 {
                if !isRunning() { break }
                continue
            }

            if connSemaphore.wait(timeout: .now() + 0.1) != .success {
                Darwin.close(clientFD)
                continue
            }

            workerQueue.async { [weak self] in
                defer {
                    Darwin.close(clientFD)
                    self?.connSemaphore.signal()
                }
                self?.handleClient(fd: clientFD)
            }
        }
    }

    private func configureSocket(_ fd: Int32, timeoutSec: Int = 15) {
        var one: Int32 = 1
        setsockopt(fd, IPPROTO_TCP, TCP_NODELAY, &one, socklen_t(MemoryLayout<Int32>.size))
        setsockopt(fd, SOL_SOCKET, SO_NOSIGPIPE, &one, socklen_t(MemoryLayout<Int32>.size))
        var tv = timeval(tv_sec: timeoutSec, tv_usec: 0)
        setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &tv, socklen_t(MemoryLayout<timeval>.size))
        setsockopt(fd, SOL_SOCKET, SO_SNDTIMEO, &tv, socklen_t(MemoryLayout<timeval>.size))
    }

    private func sendAll(_ fd: Int32, _ data: Data) -> Bool {
        return data.withUnsafeBytes { rawBuf in
            guard let base = rawBuf.baseAddress else { return true }
            var total = 0
            while total < data.count {
                let n = Darwin.send(fd, base.advanced(by: total), data.count - total, 0)
                if n <= 0 { return false }
                total += n
            }
            return true
        }
    }

    private func recvExact(_ fd: Int32, count: Int) -> Data? {
        var buf = Data(count: count)
        var got = 0
        while got < count {
            let n = buf.withUnsafeMutableBytes { rawBuf -> Int in
                guard let base = rawBuf.baseAddress else { return -1 }
                return Darwin.recv(fd, base.advanced(by: got), count - got, 0)
            }
            if n <= 0 { return nil }
            got += n
        }
        return buf
    }

    private func dialRemote(ip: String, port: UInt16) -> Int32 {
        let fd = socket(AF_INET, SOCK_STREAM, 0)
        guard fd >= 0 else { return -1 }
        configureSocket(fd, timeoutSec: 12)

        var addr = sockaddr_in()
        addr.sin_len = UInt8(MemoryLayout<sockaddr_in>.size)
        addr.sin_family = sa_family_t(AF_INET)
        addr.sin_port = port.bigEndian
        guard ip.withCString({ inet_pton(AF_INET, $0, &addr.sin_addr) == 1 }) else {
            Darwin.close(fd)
            return -1
        }
        let rc = withUnsafePointer(to: &addr) {
            $0.withMemoryRebound(to: sockaddr.self, capacity: 1) {
                Darwin.connect(fd, $0, socklen_t(MemoryLayout<sockaddr_in>.size))
            }
        }
        if rc != 0 {
            Darwin.close(fd)
            return -1
        }
        return fd
    }

    private func handleClient(fd: Int32) {
        configureSocket(fd, timeoutSec: 15)
        guard let first = recvExact(fd, count: 1) else { return }
        if first[0] == 0x05 {
            handleSOCKS5(clientFD: fd)
        } else {
            handleHTTP(firstByte: first[0], clientFD: fd)
        }
    }

    private func handleSOCKS5(clientFD: Int32) {
        guard let nmData = recvExact(clientFD, count: 1) else { return }
        let nmethods = Int(nmData[0])
        guard recvExact(clientFD, count: nmethods) != nil else { return }
        guard sendAll(clientFD, Data([0x05, 0x00])) else { return }

        guard let hdr = recvExact(clientFD, count: 4) else { return }
        guard hdr[0] == 0x05, hdr[1] == 0x01 else {
            _ = sendAll(clientFD, Data([0x05, 0x07, 0x00, 0x01, 0, 0, 0, 0, 0, 0]))
            return
        }

        let targetHost: String
        switch hdr[3] {
        case 0x01:
            guard let raw = recvExact(clientFD, count: 4) else { return }
            targetHost = "\(raw[0]).\(raw[1]).\(raw[2]).\(raw[3])"
        case 0x03:
            guard let lenData = recvExact(clientFD, count: 1),
                  let domainData = recvExact(clientFD, count: Int(lenData[0])),
                  let str = String(data: domainData, encoding: .utf8) else { return }
            targetHost = str
        default:
            _ = sendAll(clientFD, Data([0x05, 0x08, 0x00, 0x01, 0, 0, 0, 0, 0, 0]))
            return
        }

        guard let portData = recvExact(clientFD, count: 2) else { return }
        let targetPort = (UInt16(portData[0]) << 8) | UInt16(portData[1])
        guard targetPort >= 1 else { return }

        guard let ip = try? resolver.resolveSync(targetHost),
              !IPFilter.isBlockedDestinationIP(ip) else {
            _ = sendAll(clientFD, Data([0x05, 0x02, 0x00, 0x01, 0, 0, 0, 0, 0, 0]))
            return
        }

        let remoteFD = dialRemote(ip: ip, port: targetPort)
        guard remoteFD >= 0 else {
            _ = sendAll(clientFD, Data([0x05, 0x05, 0x00, 0x01, 0, 0, 0, 0, 0, 0]))
            return
        }
        defer { Darwin.close(remoteFD) }

        onEvent?("SOCKS5 -> \(targetHost):\(targetPort) (\(ip))")
        guard sendAll(clientFD, Data([0x05, 0x00, 0x00, 0x01, 0, 0, 0, 0, 0, 0])) else { return }
        relayWithInitialTLSSplit(clientFD: clientFD, remoteFD: remoteFD, targetHost: targetHost)
    }

    private func handleHTTP(firstByte: UInt8, clientFD: Int32) {
        var reqData = Data([firstByte])
        var tmp = [UInt8](repeating: 0, count: 4096)
        let sep = Data([0x0D, 0x0A, 0x0D, 0x0A])

        while reqData.range(of: sep) == nil {
            let n = Darwin.recv(clientFD, &tmp, tmp.count, 0)
            if n <= 0 { return }
            reqData.append(tmp, count: n)
            if reqData.count > 65536 { return }
        }

        guard let headerRange = reqData.range(of: sep),
              let headerText = String(data: reqData[..<headerRange.lowerBound], encoding: .isoLatin1),
              let firstLine = headerText.components(separatedBy: "\r\n").first else { return }

        let parts = firstLine.split(separator: " ")
        guard parts.count >= 2 else { return }
        let method = parts[0].uppercased()
        let target = String(parts[1])

        if method == "CONNECT" {
            let hostPort = target.split(separator: ":", maxSplits: 1)
            let targetHost = String(hostPort[0])
            let targetPort = hostPort.count == 2 ? (UInt16(hostPort[1]) ?? 0) : 443
            guard targetPort >= 1 else {
                _ = sendAll(clientFD, Data("HTTP/1.1 400 Bad Request\r\nConnection: close\r\n\r\n".utf8))
                return
            }

            guard let ip = try? resolver.resolveSync(targetHost),
                  !IPFilter.isBlockedDestinationIP(ip) else {
                _ = sendAll(clientFD, Data("HTTP/1.1 403 Forbidden\r\nConnection: close\r\n\r\n".utf8))
                return
            }

            let remoteFD = dialRemote(ip: ip, port: targetPort)
            guard remoteFD >= 0 else {
                _ = sendAll(clientFD, Data("HTTP/1.1 502 Bad Gateway\r\nConnection: close\r\n\r\n".utf8))
                return
            }
            defer { Darwin.close(remoteFD) }

            onEvent?("HTTPS -> \(targetHost):\(targetPort) (\(ip))")
            guard sendAll(clientFD, Data("HTTP/1.1 200 Connection Established\r\n\r\n".utf8)) else { return }
            relayWithInitialTLSSplit(clientFD: clientFD, remoteFD: remoteFD, targetHost: targetHost)
            return
        }

        // Plain HTTP proxy request
        guard let url = URL(string: target), let targetHost = url.host else {
            _ = sendAll(clientFD, Data("HTTP/1.1 400 Bad Request\r\nConnection: close\r\n\r\n".utf8))
            return
        }
        let targetPort = UInt16(url.port ?? 80)
        guard let ip = try? resolver.resolveSync(targetHost),
              !IPFilter.isBlockedDestinationIP(ip) else {
            _ = sendAll(clientFD, Data("HTTP/1.1 403 Forbidden\r\nConnection: close\r\n\r\n".utf8))
            return
        }

        let remoteFD = dialRemote(ip: ip, port: targetPort)
        guard remoteFD >= 0 else {
            _ = sendAll(clientFD, Data("HTTP/1.1 502 Bad Gateway\r\nConnection: close\r\n\r\n".utf8))
            return
        }
        defer { Darwin.close(remoteFD) }

        onEvent?("HTTP -> \(targetHost):\(targetPort) (\(ip))")
        var reqPath = url.path.isEmpty ? "/" : url.path
        if let q = url.query { reqPath += "?\(q)" }
        let restLines = headerText.components(separatedBy: "\r\n").dropFirst().joined(separator: "\r\n")
        var outReq = Data("\(method) \(reqPath) HTTP/1.1\r\n\(restLines)\r\n\r\n".utf8)
        if headerRange.upperBound < reqData.endIndex {
            outReq.append(reqData[headerRange.upperBound...])
        }
        guard sendAll(remoteFD, outReq) else { return }
        bidirectionalPipe(clientFD: clientFD, remoteFD: remoteFD)
    }

    private func relayWithInitialTLSSplit(clientFD: Int32, remoteFD: Int32, targetHost: String) {
        // Read first outbound client packet (TLS ClientHello)
        var firstBuf = [UInt8](repeating: 0, count: 16384)
        let n = Darwin.recv(clientFD, &firstBuf, firstBuf.count, 0)
        if n <= 0 { return }
        var firstData = Data(firstBuf[0..<n])

        if firstData.count >= 5 && firstData[0] == TLSSplitter.handshakeRecordType {
            let recLen = (Int(firstData[3]) << 8) | Int(firstData[4])
            let needed = 5 + recLen
            if needed <= 16384 && firstData.count < needed {
                if let more = recvExact(clientFD, count: needed - firstData.count) {
                    firstData.append(more)
                }
            }
            let frames = TLSSplitter.splitRecord(firstData, strategy: strategy, hintHost: targetHost)
            for (idx, frame) in frames.enumerated() {
                if !sendAll(remoteFD, frame) { return }
                if idx + 1 < frames.count {
                    usleep(Self.splitDelayUsec)
                }
            }
        } else {
            if !sendAll(remoteFD, firstData) { return }
        }

        bidirectionalPipe(clientFD: clientFD, remoteFD: remoteFD)
    }

    private func bidirectionalPipe(clientFD: Int32, remoteFD: Int32) {
        // Long idle timeout for active WebSockets / downloads
        configureSocket(clientFD, timeoutSec: 300)
        configureSocket(remoteFD, timeoutSec: 300)

        let group = DispatchGroup()
        group.enter()
        workerQueue.async {
            defer {
                Darwin.shutdown(remoteFD, SHUT_WR)
                group.leave()
            }
            var buf = [UInt8](repeating: 0, count: 65536)
            while true {
                let n = Darwin.recv(clientFD, &buf, buf.count, 0)
                if n <= 0 { break }
                if !self.sendAll(remoteFD, Data(buf[0..<n])) { break }
            }
        }

        group.enter()
        workerQueue.async {
            defer {
                Darwin.shutdown(clientFD, SHUT_WR)
                group.leave()
            }
            var buf = [UInt8](repeating: 0, count: 65536)
            while true {
                let n = Darwin.recv(remoteFD, &buf, buf.count, 0)
                if n <= 0 { break }
                if !self.sendAll(clientFD, Data(buf[0..<n])) { break }
            }
        }

        group.wait()
    }
}
