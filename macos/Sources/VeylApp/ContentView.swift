import SwiftUI
import AppKit
import VeylCore

private extension Color {
    static let veylBg = Color(red: 11/255, green: 15/255, blue: 26/255)
    static let veylSidebar = Color(red: 17/255, green: 22/255, blue: 38/255)
    static let veylCard = Color(red: 22/255, green: 27/255, blue: 46/255)
    static let veylCardInner = Color(red: 30/255, green: 37/255, blue: 61/255)
    static let veylBorder = Color(red: 38/255, green: 48/255, blue: 77/255)
    static let veylAccent = Color(red: 99/255, green: 102/255, blue: 241/255)
    static let veylGreen = Color(red: 34/255, green: 197/255, blue: 94/255)
    static let veylRed = Color(red: 220/255, green: 38/255, blue: 38/255)
    static let veylMuted = Color(red: 148/255, green: 163/255, blue: 184/255)
}

/// Smooth spring-animated pill toggle switch (slides right and turns emerald green when ON).
struct AnimatedPillSwitch: View {
    @Binding var isOn: Bool
    var onToggle: (Bool) -> Void

    var body: some View {
        ZStack(alignment: isOn ? .trailing : .leading) {
            Capsule()
                .fill(isOn ? Color.veylGreen : Color(red: 51/255, green: 65/255, blue: 85/255))
                .frame(width: 60, height: 32)
            Circle()
                .fill(Color.white)
                .shadow(color: .black.opacity(0.28), radius: 2, y: 1)
                .frame(width: 24, height: 24)
                .padding(4)
        }
        .animation(.spring(response: 0.25, dampingFraction: 0.78), value: isOn)
        .onTapGesture {
            let next = !isOn
            onToggle(next)
        }
    }
}

public struct ContentView: View {
    @ObservedObject var vm: VeylViewModel

    public init(vm: VeylViewModel) {
        self.vm = vm
    }

    private var logoImage: NSImage? {
        if let url = Bundle.module.url(forResource: "veyl_logo", withExtension: "png", subdirectory: "Resources") {
            return NSImage(contentsOf: url)
        }
        if let url = Bundle.main.url(forResource: "veyl_logo", withExtension: "png") {
            return NSImage(contentsOf: url)
        }
        return nil
    }

    public var body: some View {
        HStack(spacing: 0) {
            sidebarView
            mainAreaView
        }
        .frame(minWidth: 840, minHeight: 580)
        .background(Color.veylBg)
        .preferredColorScheme(.dark)
        .sheet(isPresented: $vm.showHelpSheet) {
            helpSheetView
        }
        .alert(vm.t("reset_confirm_title"), isPresented: $vm.showResetAlert) {
            Button(vm.t("cancel"), role: .cancel) {}
            Button(vm.t("reset_confirm_ok"), role: .destructive) {
                vm.performFullReset()
            }
        } message: {
            Text(vm.t("reset_confirm_msg"))
        }
    }

    // MARK: - Sidebar

    private var sidebarView: some View {
        VStack(alignment: .leading, spacing: 14) {
            HStack(spacing: 12) {
                if let img = logoImage {
                    Image(nsImage: img)
                        .resizable()
                        .interpolation(.high)
                        .frame(width: 40, height: 40)
                        .clipShape(RoundedRectangle(cornerRadius: 10))
                }
                VStack(alignment: .leading, spacing: 1) {
                    Text("Veyl")
                        .font(.system(size: 20, weight: .bold))
                        .foregroundColor(.white)
                    Text(VeylViewModel.appVersion)
                        .font(.system(size: 11, weight: .semibold))
                        .foregroundColor(Color(red: 129/255, green: 140/255, blue: 248/255))
                }
            }
            .padding(.horizontal, 18)
            .padding(.top, 22)

            Divider().background(Color.veylBorder).padding(.horizontal, 14)

            VStack(spacing: 6) {
                navButton(tab: .apps, label: vm.t("tab_apps"), systemImage: "square.grid.2x2")
                navButton(tab: .settings, label: vm.t("tab_settings"), systemImage: "gearshape")
                navButton(tab: .logs, label: vm.t("tab_logs"), systemImage: "terminal")
            }
            .padding(.horizontal, 12)

            Spacer()

            // Live Engine Status Pill
            VStack(alignment: .leading, spacing: 6) {
                Text(
                    vm.proxyPort > 0
                        ? "●  \(vm.t("proxy_status_on", ["port": "\(vm.proxyPort)", "strategy": vm.strategy.rawValue]))"
                        : "●  \(vm.t("proxy_status_off"))"
                )
                .font(.system(size: 11, weight: .semibold))
                .foregroundColor(vm.proxyPort > 0 ? Color.veylGreen : Color.veylRed)
                .fixedSize(horizontal: false, vertical: true)
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(12)
            .background(Color.veylCard)
            .overlay(RoundedRectangle(cornerRadius: 12).stroke(Color.veylBorder, lineWidth: 1))
            .cornerRadius(12)
            .padding(.horizontal, 12)

            // Big Red Reset Button
            Button {
                vm.showResetAlert = true
            } label: {
                Text(vm.t("btn_reset_all"))
                    .font(.system(size: 12, weight: .bold))
                    .foregroundColor(.white)
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 12)
                    .background(Color.veylRed)
                    .cornerRadius(12)
            }
            .buttonStyle(.plain)
            .padding(.horizontal, 12)
            .padding(.bottom, 18)
        }
        .frame(width: 230)
        .background(Color.veylSidebar)
    }

    private func navButton(tab: NavTab, label: String, systemImage: String) -> some View {
        let selected = (vm.activeTab == tab)
        return Button {
            vm.activeTab = tab
        } label: {
            HStack(spacing: 10) {
                Image(systemName: systemImage)
                    .font(.system(size: 13, weight: .semibold))
                Text(label)
                    .font(.system(size: 13, weight: .semibold))
                Spacer()
            }
            .foregroundColor(selected ? .white : Color.veylMuted)
            .padding(.horizontal, 14)
            .padding(.vertical, 10)
            .background(selected ? Color.veylAccent : Color.clear)
            .cornerRadius(10)
        }
        .buttonStyle(.plain)
    }

    // MARK: - Main Content Area

    private var mainAreaView: some View {
        VStack(alignment: .leading, spacing: 14) {
            // Header + '?' Help Button
            HStack {
                Text(currentPageTitle)
                    .font(.system(size: 22, weight: .bold))
                    .foregroundColor(.white)
                Spacer()
                Button {
                    vm.showHelpSheet = true
                } label: {
                    Text("?")
                        .font(.system(size: 15, weight: .bold))
                        .foregroundColor(.white)
                        .frame(width: 34, height: 34)
                        .background(Color.veylCard)
                        .overlay(Circle().stroke(Color.veylBorder, lineWidth: 1))
                        .clipShape(Circle())
                }
                .buttonStyle(.plain)
            }

            // Optional GitHub Update Banner
            if let upd = vm.updateInfo {
                HStack(spacing: 10) {
                    Text(vm.t("update_available", ["version": upd.latestTag]))
                        .font(.system(size: 12, weight: .semibold))
                        .foregroundColor(.white)
                    Spacer()
                    Button {
                        NSWorkspace.shared.open(upd.releaseURL)
                    } label: {
                        Text(vm.t("btn_download_update"))
                            .font(.system(size: 11, weight: .bold))
                            .foregroundColor(.white)
                            .padding(.horizontal, 12)
                            .padding(.vertical, 6)
                            .background(Color.veylGreen)
                            .cornerRadius(8)
                    }
                    .buttonStyle(.plain)

                    Button {
                        vm.updateInfo = nil
                    } label: {
                        Text("✕")
                            .font(.system(size: 12, weight: .bold))
                            .foregroundColor(Color.veylMuted)
                            .padding(4)
                    }
                    .buttonStyle(.plain)
                }
                .padding(.horizontal, 14)
                .padding(.vertical, 10)
                .background(Color(red: 29/255, green: 38/255, blue: 74/255))
                .overlay(RoundedRectangle(cornerRadius: 12).stroke(Color.veylAccent, lineWidth: 1))
                .cornerRadius(12)
            }

            switch vm.activeTab {
            case .apps: appsTabView
            case .settings: settingsTabView
            case .logs: logsTabView
            }
        }
        .padding(24)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
    }

    private var currentPageTitle: String {
        switch vm.activeTab {
        case .apps: return vm.t("tab_apps")
        case .settings: return vm.t("tab_settings")
        case .logs: return vm.t("tab_logs")
        }
    }

    // MARK: - Applications Tab

    private var appsTabView: some View {
        VStack(alignment: .leading, spacing: 16) {
            // Whole-Mac Card
            HStack(spacing: 16) {
                VStack(alignment: .leading, spacing: 4) {
                    Text(vm.t("whole_mac_title"))
                        .font(.system(size: 15, weight: .bold))
                        .foregroundColor(.white)
                    Text(vm.t("whole_mac_desc"))
                        .font(.system(size: 12))
                        .foregroundColor(Color.veylMuted)
                        .fixedSize(horizontal: false, vertical: true)
                }
                Spacer()
                Text(vm.wholeMacEnabled ? vm.t("state_on") : vm.t("state_off"))
                    .font(.system(size: 11, weight: .bold))
                    .foregroundColor(vm.wholeMacEnabled ? Color.veylGreen : Color.veylMuted)
                AnimatedPillSwitch(isOn: $vm.wholeMacEnabled) { next in
                    vm.toggleWholeMac(next)
                }
            }
            .padding(18)
            .background(Color.veylCard)
            .overlay(RoundedRectangle(cornerRadius: 16).stroke(Color.veylBorder, lineWidth: 1))
            .cornerRadius(16)

            // Saved Apps Header
            HStack {
                Text(vm.t("apps_header"))
                    .font(.system(size: 15, weight: .bold))
                    .foregroundColor(.white)
                Spacer()
                Button {
                    vm.addAppViaPanel()
                } label: {
                    Text(vm.t("btn_add_app"))
                        .font(.system(size: 12, weight: .bold))
                        .foregroundColor(.white)
                        .padding(.horizontal, 14)
                        .padding(.vertical, 8)
                        .background(Color.veylAccent)
                        .cornerRadius(10)
                }
                .buttonStyle(.plain)
            }

            // Apps List
            ScrollView {
                if vm.profiles.isEmpty {
                    Text(vm.t("empty_apps"))
                        .font(.system(size: 13))
                        .foregroundColor(Color.veylMuted)
                        .multilineTextAlignment(.center)
                        .frame(maxWidth: .infinity)
                        .padding(.vertical, 48)
                } else {
                    VStack(spacing: 10) {
                        ForEach(vm.profiles) { prof in
                            appCardRow(prof)
                        }
                    }
                    .padding(12)
                }
            }
            .background(Color.veylCard)
            .overlay(RoundedRectangle(cornerRadius: 16).stroke(Color.veylBorder, lineWidth: 1))
            .cornerRadius(16)
        }
    }

    private func appCardRow(_ prof: AppProfile) -> some View {
        let running = vm.runningIds.contains(prof.id)
        return HStack(spacing: 12) {
            VStack(alignment: .leading, spacing: 4) {
                HStack(spacing: 8) {
                    Text(prof.name)
                        .font(.system(size: 14, weight: .bold))
                        .foregroundColor(.white)
                    Text(vm.t("adapter_\(prof.adapter)"))
                        .font(.system(size: 10, weight: .bold))
                        .foregroundColor(Color(red: 147/255, green: 197/255, blue: 253/255))
                        .padding(.horizontal, 8)
                        .padding(.vertical, 3)
                        .background(Color.veylSidebar)
                        .cornerRadius(6)
                    Text(running ? "● \(vm.t("status_running"))" : "● \(vm.t("status_idle"))")
                        .font(.system(size: 11, weight: .semibold))
                        .foregroundColor(running ? Color.veylGreen : Color.veylMuted)
                }
                Text(prof.appPath)
                    .font(.system(size: 11))
                    .foregroundColor(Color.veylMuted)
                    .lineLimit(1)
                    .truncationMode(.middle)
            }
            Spacer()

            Button {
                vm.startProfile(prof)
            } label: {
                Text(vm.t("btn_launch"))
                    .font(.system(size: 12, weight: .bold))
                    .foregroundColor(.white)
                    .padding(.horizontal, 14)
                    .padding(.vertical, 7)
                    .background(Color(red: 22/255, green: 163/255, blue: 74/255))
                    .cornerRadius(9)
            }
            .buttonStyle(.plain)

            Button {
                vm.stopProfile(prof)
            } label: {
                Text(vm.t("btn_stop"))
                    .font(.system(size: 12, weight: .bold))
                    .foregroundColor(.white)
                    .padding(.horizontal, 14)
                    .padding(.vertical, 7)
                    .background(running ? Color(red: 225/255, green: 29/255, blue: 72/255) : Color(red: 42/255, green: 51/255, blue: 80/255))
                    .cornerRadius(9)
            }
            .buttonStyle(.plain)

            Button {
                vm.removeProfile(prof)
            } label: {
                Text("✕")
                    .font(.system(size: 12, weight: .bold))
                    .foregroundColor(.white)
                    .frame(width: 30, height: 30)
                    .background(Color(red: 42/255, green: 51/255, blue: 80/255))
                    .cornerRadius(9)
            }
            .buttonStyle(.plain)
        }
        .padding(14)
        .background(Color.veylCardInner)
        .overlay(RoundedRectangle(cornerRadius: 13).stroke(running ? Color.veylGreen : Color.veylBorder, lineWidth: 1))
        .cornerRadius(13)
    }

    // MARK: - Settings Tab

    private var settingsTabView: some View {
        VStack(alignment: .leading, spacing: 16) {
            VStack(alignment: .leading, spacing: 10) {
                Text(vm.t("settings_general"))
                    .font(.system(size: 15, weight: .bold))
                    .foregroundColor(.white)
                Toggle(isOn: Binding(
                    get: { vm.autoStartEnabled },
                    set: { vm.toggleAutoStart($0) }
                )) {
                    Text(vm.t("chk_autostart"))
                        .font(.system(size: 13))
                        .foregroundColor(.white)
                }
                .toggleStyle(.checkbox)
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(18)
            .background(Color.veylCard)
            .overlay(RoundedRectangle(cornerRadius: 16).stroke(Color.veylBorder, lineWidth: 1))
            .cornerRadius(16)

            // 10 Live Languages List
            VStack(alignment: .leading, spacing: 10) {
                Text(vm.t("settings_lang"))
                    .font(.system(size: 15, weight: .bold))
                    .foregroundColor(.white)
                ScrollView {
                    VStack(spacing: 6) {
                        ForEach(Translations.languages) { item in
                            let selected = (item.code == vm.lang)
                            Button {
                                vm.selectLanguage(item.code)
                            } label: {
                                HStack {
                                    Text(selected ? "✓  \(item.label) (\(item.code.uppercased()))" : "    \(item.label) (\(item.code.uppercased()))")
                                        .font(.system(size: 13, weight: selected ? .semibold : .regular))
                                        .foregroundColor(selected ? .white : Color.veylMuted)
                                    Spacer()
                                }
                                .padding(.horizontal, 14)
                                .padding(.vertical, 9)
                                .background(selected ? Color.veylAccent : Color.veylCardInner)
                                .cornerRadius(10)
                            }
                            .buttonStyle(.plain)
                        }
                    }
                }
            }
            .padding(18)
            .background(Color.veylCard)
            .overlay(RoundedRectangle(cornerRadius: 16).stroke(Color.veylBorder, lineWidth: 1))
            .cornerRadius(16)
        }
    }

    // MARK: - Logs Tab

    private var logsTabView: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack {
                Spacer()
                Button {
                    vm.clearLogs()
                } label: {
                    Text(vm.t("btn_clear_log"))
                        .font(.system(size: 12, weight: .bold))
                        .foregroundColor(.white)
                        .padding(.horizontal, 14)
                        .padding(.vertical, 7)
                        .background(Color(red: 42/255, green: 51/255, blue: 80/255))
                        .cornerRadius(9)
                }
                .buttonStyle(.plain)
            }

            ScrollView {
                LazyVStack(alignment: .leading, spacing: 4) {
                    ForEach(vm.logEntries) { entry in
                        Text(entry.render(lang: vm.lang))
                            .font(.system(size: 12, design: .monospaced))
                            .foregroundColor(Color(red: 203/255, green: 213/255, blue: 225/255))
                            .textSelection(.enabled)
                    }
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(14)
            }
            .background(Color.veylCard)
            .overlay(RoundedRectangle(cornerRadius: 14).stroke(Color.veylBorder, lineWidth: 1))
            .cornerRadius(14)
        }
    }

    // MARK: - Help Sheet

    private var helpSheetView: some View {
        VStack(alignment: .leading, spacing: 14) {
            Text(vm.t("help_title"))
                .font(.system(size: 18, weight: .bold))
                .foregroundColor(.white)
            ScrollView {
                Text(vm.t("help_body"))
                    .font(.system(size: 13))
                    .foregroundColor(Color(red: 203/255, green: 213/255, blue: 225/255))
                    .frame(maxWidth: .infinity, alignment: .leading)
            }
            Button {
                vm.showHelpSheet = false
            } label: {
                Text(vm.t("help_close"))
                    .font(.system(size: 13, weight: .bold))
                    .foregroundColor(.white)
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 10)
                    .background(Color.veylAccent)
                    .cornerRadius(10)
            }
            .buttonStyle(.plain)
        }
        .padding(22)
        .frame(width: 480, height: 370)
        .background(Color.veylBg)
        .preferredColorScheme(.dark)
    }
}
