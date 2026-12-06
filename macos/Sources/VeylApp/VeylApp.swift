import SwiftUI
import AppKit

final class VeylAppDelegate: NSObject, NSApplicationDelegate {
    var onTerminate: (() -> Void)?

    func applicationWillTerminate(_ notification: Notification) {
        onTerminate?()
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool {
        true
    }
}

@main
struct VeylApp: App {
    @NSApplicationDelegateAdaptor(VeylAppDelegate.self) private var appDelegate
    @StateObject private var vm = VeylViewModel()

    var body: some Scene {
        WindowGroup("Veyl") {
            ContentView(vm: vm)
                .onAppear {
                    appDelegate.onTerminate = { [weak vm] in
                        MainActor.assumeIsolated {
                            vm?.shutdownCleanly()
                        }
                    }
                }
        }
        .windowResizability(.contentMinSize)
    }
}
