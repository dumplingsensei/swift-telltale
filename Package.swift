// swift-tools-version:6.0
import PackageDescription

let package = Package(
  name: "swift-telltale",
  platforms: [.macOS(.v13)],
  products: [
    .executable(name: "telltale", targets: ["telltale"])
  ],
  targets: [
    .target(name: "TelltaleCore"),
    .executableTarget(name: "telltale", dependencies: ["TelltaleCore"]),
    .testTarget(name: "TelltaleCoreTests", dependencies: ["TelltaleCore"]),
  ]
)
