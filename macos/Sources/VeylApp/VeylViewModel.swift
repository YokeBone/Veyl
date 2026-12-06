import Foundation
import SwiftUI
import AppKit
import UniformTypeIdentifiers
import VeylCore

public enum NavTab: String, CaseIterable {
    case apps, settings, logs
}

public struct LogEntry: Identifiable {
    public let id = UUID()
    public let timestamp: String
    public let key: String?
    public let params: [String: String]
    public let rawText: String?

    public func render(lang: String) -> String {
        if let k = key {
            return "[\(timestamp)] \(Translations.t(lang, k, params))"
        }
        return rawText ?? ""
    }
}

private struct PersistedConfig: Codable {
    var language: String
    var profiles: [AppProfile]
}

@MainActor
public final class VeylViewModel: ObservableObject {
    public static let appVersion = "v2.2.0"

    @Published public var lang: String = "en"
    @Published public var activeTab: NavTab = .apps
    @Published public var wholeMacEnabled: Bool = false
    @Published public var autoStartEnabled: Bool = false
    @Published public var proxyPort: UInt16 = 0
    @Published public var strategy: TLSSplitStrategy = .sniSplit
    @Published public var profiles: [AppProfile] = []
    @Published public var runningIds: Set<String> = []
    @Published public var logEntries: [LogEntry] = []
    @Published public var updateInfo: UpdateInfo?
    @Published public var showHelpSheet: Bool = false
    @Published public var showResetAlert: Bool = false

    private let resolver = DoHResolver()
    private var proxyServer: UnifiedProxyServer?
    private var watchTimer: Timer?

    private static var configURL: URL {
        FileManager.default.homeDirectoryForCurrentUser
            .appendingPathComponent("Library/Application Support/Veyl/config.json")
    }

    public init() {
        // Crash recovery: clean any stale 127.0.0.1 macOS system proxy on startup
        let recovered = MacSystemControl.recoverStaleProxy()
        loadConfig()
        autoStartEnabled = MacSystemControl.isAutoStartEnabled()
        if recovered {
            appendLogKey("log_recovered")
        }
        startProxy()
        startRunningWatcher()
        startUpdateCheck()
    }

    public func t(_ key: String, _ params: [String: String] = [:]) -> String {
        Translations.t(lang, key, params)
    }

    private func nowTimestamp() -> String {
        let f = DateFormatter()
        f.dateFormat = "HH:mm:ss"
        return f.string(from: Date())
    }

    public func appendLogKey(_ key: String, _ params: [String: String] = [:]) {
        logEntries.append(LogEntry(timestamp: nowTimestamp(), key: key, params: params, rawText: nil))
        if logEntries.count > 500 {
            logEntries.removeFirst(logEntries.count - 500)
        }
    }

    public func appendLogRaw(_ text: String) {
        logEntries.append(LogEntry(timestamp: nowTimestamp(), key: nil, params: [:], rawText: "[\(nowTimestamp())] \(text)"))
        if logEntries.count > 500 {
            logEntries.removeFirst(logEntries.count - 500)
        }
    }

    public func clearLogs() {
        logEntries.removeAll()
    }

    // MARK: - Persistence

    private func loadConfig() {
        if let data = try? Data(contentsOf: Self.configURL),
           let cfg = try? JSONDecoder().decode(PersistedConfig.self, from: data) {
            self.lang = cfg.language
            self.profiles = cfg.profiles
            return
        }
        self.lang = "en"
        if let dc = MacSystemControl.findDefaultDiscord() {
            self.profiles = [dc]
        } else {
            self.profiles = []
        }
        saveConfig()
    }

    private func saveConfig() {
        let dir = Self.configURL.deletingLastPathComponent()
        try? FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        let cfg = PersistedConfig(language: lang, profiles: profiles)
        if let data = try? JSONEncoder().encode(cfg) {
            try? data.write(to: Self.configURL, options: .atomic)
        }
    }

    // MARK: - Engine & Watchers

    private func startProxy() {
        let srv = UnifiedProxyServer(host: "127.0.0.1", port: 18080, strategy: strategy, resolver: resolver) { [weak self] msg in
            Task { @MainActor [weak self] in
                self?.appendLogRaw(msg)
            }
        }
        do {
            let boundPort = try srv.start()
            self.proxyServer = srv
            self.proxyPort = boundPort
            appendLogKey("log_ready", ["port": "\(boundPort)", "strategy": strategy.rawValue])
        } catch {
            self.proxyPort = 0
            appendLogRaw("Proxy start error: \(error.localizedDescription)")
        }
    }

    private func startRunningWatcher() {
        refreshRunningStates()
        watchTimer = Timer.scheduledTimer(withTimeInterval: 2.5, repeats: true) { [weak self] _ in
            Task { @MainActor [weak self] in
                self?.refreshRunningStates()
            }
        }
    }

    private func refreshRunningStates() {
        var active = Set<String>()
        for p in profiles where MacSystemControl.isAppRunning(p) {
            active.insert(p.id)
        }
        if active != runningIds {
            runningIds = active
        }
    }

    private func startUpdateCheck() {
        Task {
            try? await Task.sleep(nanoseconds: 1_500_000_000)
            if let info = await UpdateChecker.check(currentVersion: Self.appVersion) {
                self.updateInfo = info
            }
        }
    }

    // MARK: - User Actions

    public func selectLanguage(_ code: String) {
        lang = code
        saveConfig()
    }

    public func toggleWholeMac(_ enabled: Bool) {
        guard proxyPort > 0 else {
            wholeMacEnabled = false
            return
        }
        wholeMacEnabled = enabled
        MacSystemControl.setSystemProxy(enabled: enabled, host: "127.0.0.1", port: proxyPort)
        appendLogKey(enabled ? "log_whole_on" : "log_whole_off", ["port": "\(proxyPort)"])
    }

    public func toggleAutoStart(_ enabled: Bool) {
        autoStartEnabled = enabled
        MacSystemControl.setAutoStart(enabled: enabled)
    }

    public func addAppViaPanel() {
        let panel = NSOpenPanel()
        panel.canChooseFiles = true
        panel.canChooseDirectories = false
        panel.allowsMultipleSelection = false
        panel.allowedContentTypes = [.applicationBundle]
        panel.directoryURL = URL(fileURLWithPath: "/Applications")

        if panel.runModal() == .OK, let url = panel.url {
            let appPath = url.path
            let name = url.deletingPathExtension().lastPathComponent
            let bundleId = Bundle(url: url)?.bundleIdentifier
            let adapter = MacSystemControl.detectAdapter(appPath: appPath)
            let prof = AppProfile(name: name, appPath: appPath, bundleIdentifier: bundleId, adapter: adapter)
            profiles.append(prof)
            saveConfig()
            refreshRunningStates()
        }
    }

    public func removeProfile(_ profile: AppProfile) {
        profiles.removeAll { $0.id == profile.id }
        saveConfig()
    }

    public func startProfile(_ profile: AppProfile) {
        guard proxyPort > 0 else { return }
        if MacSystemControl.isAppRunning(profile) {
            MacSystemControl.stopApp(profile)
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.8) { [weak self] in
                guard let self = self else { return }
                MacSystemControl.launchApp(profile, proxyPort: self.proxyPort)
                self.refreshRunningStates()
            }
        } else {
            MacSystemControl.launchApp(profile, proxyPort: proxyPort)
        }
        runningIds.insert(profile.id)
        appendLogKey("log_launched", ["name": profile.name, "adapter": profile.adapter])
    }

    public func stopProfile(_ profile: AppProfile) {
        MacSystemControl.stopApp(profile)
        runningIds.remove(profile.id)
        appendLogKey("log_stopped", ["name": profile.name])
    }

    public func performFullReset() {
        wholeMacEnabled = false
        MacSystemControl.setSystemProxy(enabled: false)
        autoStartEnabled = false
        MacSystemControl.setAutoStart(enabled: false)
        try? FileManager.default.removeItem(at: Self.configURL.deletingLastPathComponent())
        let keepLang = lang
        profiles = MacSystemControl.findDefaultDiscord().map { [$0] } ?? []
        lang = keepLang
        saveConfig()
        appendLogKey("log_reset")
    }

    public func shutdownCleanly() {
        watchTimer?.invalidate()
        if wholeMacEnabled {
            MacSystemControl.setSystemProxy(enabled: false)
            wholeMacEnabled = false
        }
        proxyServer?.stop()
    }
}
