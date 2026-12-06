import XCTest
@testable import VeylCore

final class VeylCoreTests: XCTestCase {
    private func makeMockClientHello(host: String) -> Data {
        let hostBytes = [UInt8](host.utf8)
        let sniEntryLen = 1 + 2 + hostBytes.count
        let sniListLen = sniEntryLen
        let sniExtLen = 2 + sniListLen

        var ext = Data()
        // Extension type 0x0000 (SNI)
        ext.append(contentsOf: [0x00, 0x00])
        ext.append(contentsOf: [UInt8(sniExtLen >> 8), UInt8(sniExtLen & 0xFF)])
        ext.append(contentsOf: [UInt8(sniListLen >> 8), UInt8(sniListLen & 0xFF)])
        ext.append(0x00) // host_name
        ext.append(contentsOf: [UInt8(hostBytes.count >> 8), UInt8(hostBytes.count & 0xFF)])
        ext.append(contentsOf: hostBytes)

        var body = Data()
        body.append(contentsOf: [0x03, 0x03]) // legacy_version TLS 1.2
        body.append(Data(repeating: 0xAA, count: 32)) // random
        body.append(0x00) // session_id_len = 0
        body.append(contentsOf: [0x00, 0x02, 0x13, 0x01]) // cipher_suites = TLS_AES_128_GCM_SHA256
        body.append(contentsOf: [0x01, 0x00]) // compression_methods = null
        body.append(contentsOf: [UInt8(ext.count >> 8), UInt8(ext.count & 0xFF)])
        body.append(ext)

        var handshake = Data()
        handshake.append(0x01) // ClientHello
        handshake.append(contentsOf: [UInt8((body.count >> 16) & 0xFF), UInt8((body.count >> 8) & 0xFF), UInt8(body.count & 0xFF)])
        handshake.append(body)

        var record = Data()
        record.append(0x16) // Handshake record
        record.append(contentsOf: [0x03, 0x01]) // record version
        record.append(contentsOf: [UInt8(handshake.count >> 8), UInt8(handshake.count & 0xFF)])
        record.append(handshake)
        return record
    }

    func testIPFilterBlocksSSRFAndNonPublicIPs() {
        for bad in ["127.0.0.1", "169.254.169.254", "0.0.0.0", "10.0.0.1", "172.16.0.5", "192.168.1.1", "::1", "fe80::1", "not-an-ip"] {
            XCTAssertTrue(IPFilter.isBlockedDestinationIP(bad), "Expected blocked IP: \(bad)")
        }
        XCTAssertFalse(IPFilter.isBlockedDestinationIP("162.159.135.232"))
        XCTAssertFalse(IPFilter.isBlockedDestinationIP("1.1.1.1"))
    }

    func testRelayHostAllowlistAndHostnameValidation() {
        XCTAssertTrue(IPFilter.isAllowedRelayHost("updates.discord.com"))
        XCTAssertTrue(IPFilter.isAllowedRelayHost("stable.dl2.discordapp.net"))
        XCTAssertFalse(IPFilter.isAllowedRelayHost("169.254.169.254"))
        XCTAssertFalse(IPFilter.isAllowedRelayHost("evil-discord.com"))
        XCTAssertFalse(IPFilter.isAllowedRelayHost("discord.com.evil.org"))

        XCTAssertEqual(try IPFilter.validateHostname("Discord.COM."), "discord.com")
        for invalid in ["discord.com&type=TXT", "host\r\n", "a b.com", "", "../etc/passwd"] {
            XCTAssertThrowsError(try IPFilter.validateHostname(invalid))
        }
    }

    func testTLSSplitterSplitsMidSNIAndReassemblesExactly() {
        let record = makeMockClientHello(host: "discord.com")
        let originalPayload = record.dropFirst(5)

        let frames = TLSSplitter.splitRecord(record, strategy: .sniSplit, hintHost: "discord.com")
        XCTAssertEqual(frames.count, 2)

        var reassembled = Data()
        let fullNeedle = Data("discord.com".utf8)
        for frame in frames {
            XCTAssertEqual(frame[0], 0x16)
            let len = (Int(frame[3]) << 8) | Int(frame[4])
            XCTAssertEqual(frame.count, 5 + len)
            let payload = frame.dropFirst(5)
            XCTAssertNil(payload.range(of: fullNeedle), "Full hostname must not appear in a single split record")
            reassembled.append(payload)
        }
        XCTAssertEqual(reassembled, Data(originalPayload))
    }

    func testMultiRecordSplitAndNonTLSPassthrough() {
        let record = makeMockClientHello(host: "updates.discord.com")
        let frames = TLSSplitter.splitRecord(record, strategy: .multiRecord, hintHost: "updates.discord.com")
        XCTAssertGreaterThan(frames.count, 10)
        let reassembled = frames.reduce(into: Data()) { $0.append($1.dropFirst(5)) }
        XCTAssertEqual(reassembled, Data(record.dropFirst(5)))

        let plain = Data("GET / HTTP/1.1\r\nHost: example.com\r\n\r\n".utf8)
        XCTAssertEqual(TLSSplitter.splitRecord(plain), [plain])
    }

    func testUpdateCheckerSemverAndURLValidation() {
        XCTAssertTrue(UpdateChecker.isNewer(current: "v2.2.0", latest: "v2.2.1"))
        XCTAssertTrue(UpdateChecker.isNewer(current: "v2.2.0", latest: "v3.0.0"))
        XCTAssertFalse(UpdateChecker.isNewer(current: "v2.2.0", latest: "v2.2.0"))
        XCTAssertFalse(UpdateChecker.isNewer(current: "v2.2.0", latest: "v2.1.9"))
        XCTAssertTrue(UpdateChecker.isSafeReleaseURL("https://github.com/YokeBone/Veyl/releases/tag/v2.3.0"))
        XCTAssertFalse(UpdateChecker.isSafeReleaseURL("https://evil.example/Veyl.dmg"))
    }

    func testProxyStartsBindsAndStopsCleanly() throws {
        let proxy = UnifiedProxyServer(host: "127.0.0.1", port: 0)
        let boundPort = try proxy.start()
        XCTAssertGreaterThan(boundPort, 0)
        proxy.stop()
    }
}
