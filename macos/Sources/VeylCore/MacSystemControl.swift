import Foundation
import AppKit
import Darwin

public struct AppProfile: Codable, Identifiable, Equatable, Sendable {
    public let id: String
    public var name: String
    public var appPath: String
    public var bundleIdentifier: String?
    public var adapter: String

    public init(id: String = UUID().uuidString.prefix(8).lowercased(), name: String, appPath: String, bundleIdentifier: String? = nil, adapter: String) {
        self.id = String(id)
        self.name = name
        self.appPath = appPath
        self.bundleIdentifier = bundleIdentifier
        self.adapter = adapter
    }
}

public enum MacSystemControl {
    private static let launchAgentLabel = "com.yokebone.veyl"
    private static let bypassDomains = ["localhost", "127.0.0.1", "*.local", "169.254/16", "10.0.0.0/8", "192.168.0.0/16"]

    // MARK: - Safe Process Execution (No Shell String Interpolation!)

    @discardableResult
    private static func runTool(_ path: String, args: [String]) -> String {
        let proc = Process()
        proc.executableURL = URL(fileURLWithPath: path)
        proc.arguments = args
        let pipe = Pipe()
        proc.standardOutput = pipe
        proc.standardError = Pipe()
        do {
            try proc.run()
            proc.waitUntilExit()
            let data = pipe.fileHandleForReading.readDataToEndOfFile()
            return String(data: data, encoding: .utf8) ?? ""
        } catch {
            return ""
        }
    }

    // MARK: - Active Network Services & Whole-Mac Proxy

    public static func listNetworkServices() -> [String] {
        let out = runTool("/usr/sbin/networksetup", args: ["-listallnetworkservices"])
        return out
            .components(separatedBy: .newlines)
            .map { $0.trimmingCharacters(in: .whitespaces) }
            .filter { !$0.isEmpty && !$0.hasPrefix("An asterisk") && !$0.hasPrefix("*") }
    }

    public static func setSystemProxy(enabled: Bool, host: String = "127.0.0.1", port: UInt16 = 18080) {
        for svc in listNetworkServices() {
            if enabled {
                runTool("/usr/sbin/networksetup", args: ["-setwebproxy", svc, host, "\(port)"])
                runTool("/usr/sbin/networksetup", args: ["-setsecurewebproxy", svc, host, "\(port)"])
                runTool("/usr/sbin/networksetup", args: ["-setwebproxystate", svc, "on"])
                runTool("/usr/sbin/networksetup", args: ["-setsecurewebproxystate", svc, "on"])
                runTool("/usr/sbin/networksetup", args: ["-setproxybypassdomains", svc] + bypassDomains)
            } else {
                runTool("/usr/sbin/networksetup", args: ["-setwebproxystate", svc, "off"])
                runTool("/usr/sbin/networksetup", args: ["-setsecurewebproxystate", svc, "off"])
            }
        }
    }

    private static func isLocalPortListening(_ port: UInt16) -> Bool {
        let fd = socket(AF_INET, SOCK_STREAM, 0)
        guard fd >= 0 else { return false }
        defer { Darwin.close(fd) }
        var addr = sockaddr_in()
        addr.sin_len = UInt8(MemoryLayout<sockaddr_in>.size)
        addr.sin_family = sa_family_t(AF_INET)
        addr.sin_port = port.bigEndian
        _ = "127.0.0.1".withCString { inet_pton(AF_INET, $0, &addr.sin_addr) }
        return withUnsafePointer(to: &addr) {
            $0.withMemoryRebound(to: sockaddr.self, capacity: 1) {
                Darwin.connect(fd, $0, socklen_t(MemoryLayout<sockaddr_in>.size)) == 0
            }
        }
    }

    /// Crash-safe startup recovery: clears any stale 127.0.0.1 proxy left after unexpected shutdown/crash.
    @discardableResult
    public static func recoverStaleProxy() -> Bool {
        var recovered = false
        for svc in listNetworkServices() {
            let info = runTool("/usr/sbin/networksetup", args: ["-getsecurewebproxy", svc])
            let lines = info.components(separatedBy: .newlines)
            var enabled = false
            var server = ""
            var port: UInt16 = 0
            for line in lines {
                if line.hasPrefix("Enabled:") && line.contains("Yes") { enabled = true }
                if line.hasPrefix("Server:") { server = line.replacingOccurrences(of: "Server:", with: "").trimmingCharacters(in: .whitespaces) }
                if line.hasPrefix("Port:") { port = UInt16(line.replacingOccurrences(of: "Port:", with: "").trimmingCharacters(in: .whitespaces)) ?? 0 }
            }
            if enabled && (server == "127.0.0.1" || server == "localhost") && (port == 0 || !isLocalPortListening(port)) {
                runTool("/usr/sbin/networksetup", args: ["-setwebproxystate", svc, "off"])
                runTool("/usr/sbin/networksetup", args: ["-setsecurewebproxystate", svc, "off"])
                recovered = true
            }
        }
        return recovered
    }

    // MARK: - LaunchAgent Auto-Start (No Admin Required)

    private static var launchAgentURL: URL {
        FileManager.default.homeDirectoryForCurrentUser
            .appendingPathComponent("Library/LaunchAgents/\(launchAgentLabel).plist")
    }

    public static func isAutoStartEnabled() -> Bool {
        FileManager.default.fileExists(atPath: launchAgentURL.path)
    }

    public static func setAutoStart(enabled: Bool) {
        let fm = FileManager.default
        if !enabled {
            try? fm.removeItem(at: launchAgentURL)
            return
        }
        let dir = launchAgentURL.deletingLastPathComponent()
        try? fm.createDirectory(at: dir, withIntermediateDirectories: true)

        let execPath = Bundle.main.executablePath ?? ProcessInfo.processInfo.arguments[0]
        let plist: [String: Any] = [
            "Label": launchAgentLabel,
            "ProgramArguments": [execPath],
            "RunAtLoad": true,
            "KeepAlive": false
        ]
        if let data = try? PropertyListSerialization.data(fromPropertyList: plist, format: .xml, options: 0) {
            try? data.write(to: launchAgentURL, options: .atomic)
        }
    }

    // MARK: - App Detection, Launch & Safe Termination

    public static func detectAdapter(appPath: String) -> String {
        let name = URL(fileURLWithPath: appPath).deletingPathExtension().lastPathComponent.lowercased()
        if name.contains("discord") { return "discord" }
        if name.contains("firefox") || name.contains("librewolf") || name.contains("zen") { return "firefox" }
        if ["chrome", "edge", "brave", "opera", "vivaldi", "spotify", "slack", "code", "whatsapp", "notion", "figma"].contains(where: { name.contains($0) }) {
            return "chromium"
        }
        let fm = FileManager.default
        if fm.fileExists(atPath: "\(appPath)/Contents/Resources/app.asar") ||
           fm.fileExists(atPath: "\(appPath)/Contents/Frameworks/Electron Framework.framework") {
            return "chromium"
        }
        return "generic_env"
    }

    public static func findDefaultDiscord() -> AppProfile? {
        let candidates = ["/Applications/Discord.app", "\(NSHomeDirectory())/Applications/Discord.app"]
        for path in candidates where FileManager.default.fileExists(atPath: path) {
            let bundleId = Bundle(path: path)?.bundleIdentifier ?? "com.hnc.Discord"
            return AppProfile(id: "discord-default", name: "Discord", appPath: path, bundleIdentifier: bundleId, adapter: "discord")
        }
        return nil
    }

    public static func isAppRunning(_ profile: AppProfile) -> Bool {
        let apps = NSWorkspace.shared.runningApplications
        if let bid = profile.bundleIdentifier, !bid.isEmpty {
            if apps.contains(where: { $0.bundleIdentifier == bid }) { return true }
        }
        return apps.contains(where: { $0.bundleURL?.path == profile.appPath })
    }

    public static func stopApp(_ profile: AppProfile) {
        let apps = NSWorkspace.shared.runningApplications
        for app in apps {
            // Never terminate Apple system services or Veyl itself
            if let bid = app.bundleIdentifier, bid.hasPrefix("com.apple.") || bid == Bundle.main.bundleIdentifier {
                continue
            }
            let matchBundle = (profile.bundleIdentifier != nil && app.bundleIdentifier == profile.bundleIdentifier)
            let matchPath = (app.bundleURL?.path == profile.appPath)
            if matchBundle || matchPath {
                app.terminate()
            }
        }
    }

    public static func launchApp(_ profile: AppProfile, proxyPort: UInt16) {
        let appURL = URL(fileURLWithPath: profile.appPath)
        guard let bundle = Bundle(url: appURL), let execURL = bundle.executableURL else { return }

        let proxyHTTP = "http://127.0.0.1:\(proxyPort)"
        let proxySOCKS = "socks5h://127.0.0.1:\(proxyPort)"
        var env = ProcessInfo.processInfo.environment
        env["HTTP_PROXY"] = proxyHTTP
        env["HTTPS_PROXY"] = proxyHTTP
        env["http_proxy"] = proxyHTTP
        env["https_proxy"] = proxyHTTP
        env["ALL_PROXY"] = proxySOCKS
        env["all_proxy"] = proxySOCKS
        env["NO_PROXY"] = "localhost,127.0.0.1"

        var args: [String] = []
        switch profile.adapter {
        case "discord", "chromium":
            args = ["--proxy-server=\(proxyHTTP)", "--disable-quic"]
        case "firefox":
            let profDir = FileManager.default.homeDirectoryForCurrentUser
                .appendingPathComponent("Library/Application Support/Veyl/firefox-profile")
            try? FileManager.default.createDirectory(at: profDir, withIntermediateDirectories: true)
            let userJS = """
            user_pref("network.proxy.type", 1);
            user_pref("network.proxy.http", "127.0.0.1");
            user_pref("network.proxy.http_port", \(proxyPort));
            user_pref("network.proxy.ssl", "127.0.0.1");
            user_pref("network.proxy.ssl_port", \(proxyPort));
            user_pref("network.proxy.socks", "127.0.0.1");
            user_pref("network.proxy.socks_port", \(proxyPort));
            user_pref("network.proxy.socks_version", 5);
            user_pref("network.proxy.socks_remote_dns", true);
            user_pref("network.http.http3.enable", false);
            """
            try? userJS.write(to: profDir.appendingPathComponent("user.js"), atomically: true, encoding: .utf8)
            args = ["-no-remote", "-profile", profDir.path]
        default:
            break
        }

        let proc = Process()
        proc.executableURL = execURL
        proc.arguments = args
        proc.environment = env
        try? proc.run()
    }
}
