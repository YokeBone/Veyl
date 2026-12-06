import Foundation

public struct UpdateInfo: Sendable, Equatable {
    public let latestTag: String
    public let releaseURL: URL

    public init(latestTag: String, releaseURL: URL) {
        self.latestTag = latestTag
        self.releaseURL = releaseURL
    }
}

public enum UpdateChecker {
    public static let apiURL = URL(string: "https://api.github.com/repos/YokeBone/Veyl/releases/latest")!
    public static let allowedPrefix = "https://github.com/YokeBone/Veyl/"

    public static func parseVersion(_ tag: String) -> (Int, Int, Int) {
        let cleaned = tag.trimmingCharacters(in: .whitespacesAndNewlines)
            .replacingOccurrences(of: "v", with: "", options: [.anchored, .caseInsensitive])
        let comps = cleaned.split(separator: ".").compactMap { Int($0.prefix(while: { $0.isNumber })) }
        let major = comps.count > 0 ? comps[0] : 0
        let minor = comps.count > 1 ? comps[1] : 0
        let patch = comps.count > 2 ? comps[2] : 0
        return (major, minor, patch)
    }

    public static func isNewer(current: String, latest: String) -> Bool {
        let c = parseVersion(current)
        let l = parseVersion(latest)
        if l.0 != c.0 { return l.0 > c.0 }
        if l.1 != c.1 { return l.1 > c.1 }
        return l.2 > c.2
    }

    public static func isSafeReleaseURL(_ urlStr: String) -> Bool {
        urlStr.hasPrefix(allowedPrefix)
    }

    public static func check(currentVersion: String) async -> UpdateInfo? {
        let cfg = URLSessionConfiguration.ephemeral
        cfg.timeoutIntervalForRequest = 5
        cfg.connectionProxyDictionary = [:]
        let session = URLSession(configuration: cfg)

        var req = URLRequest(url: apiURL)
        req.setValue("application/vnd.github+json", forHTTPHeaderField: "Accept")
        req.setValue("Veyl-macOS/\(currentVersion)", forHTTPHeaderField: "User-Agent")

        guard let (data, _) = try? await session.data(for: req),
              data.count <= 131_072,
              let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              let tag = json["tag_name"] as? String,
              isNewer(current: currentVersion, latest: tag) else {
            return nil
        }

        let rawURL = (json["html_url"] as? String) ?? ""
        let safeStr = isSafeReleaseURL(rawURL) ? rawURL : (allowedPrefix + "releases/latest")
        guard let url = URL(string: safeStr) else { return nil }
        return UpdateInfo(latestTag: tag, releaseURL: url)
    }
}
