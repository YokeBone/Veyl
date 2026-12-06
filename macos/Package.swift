// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "Veyl",
    platforms: [
        .macOS(.v13)
    ],
    products: [
        .library(name: "VeylCore", targets: ["VeylCore"]),
        .executable(name: "Veyl", targets: ["VeylApp"])
    ],
    targets: [
        .target(
            name: "VeylCore",
            path: "Sources/VeylCore"
        ),
        .executableTarget(
            name: "VeylApp",
            dependencies: ["VeylCore"],
            path: "Sources/VeylApp",
            resources: [
                .copy("Resources")
            ]
        ),
        .testTarget(
            name: "VeylCoreTests",
            dependencies: ["VeylCore"],
            path: "Tests/VeylCoreTests"
        )
    ]
)
