import Foundation

/// How long the parts of one run of `telltale fail-before` took: what `--times` writes. Like
/// `FailBeforeReport`, this is the engine's output and not a receipt format. It holds names and
/// seconds only: no path, no command line, no commit.
///
/// A part is a stretch of time in which commands of one kind ran one after the other, timed where the
/// tool starts each command and waits for it to end. The parts are in the order they happened. The time
/// between commands, in which the tool did its own work, is the last part, `leftOver`. The parts, with
/// it, sum to the whole.
public struct FailBeforeTimes: Codable, Sendable, Equatable {
  /// What a part is of.
  public enum Name: String, Codable, Sendable, CaseIterable {
    /// git commands that read the repository or make a commit of it.
    case git
    /// `git clone` and `git checkout`: a copy of the project to build in.
    case clone
    /// `swift package describe`: reading the package's description.
    case describe
    /// A run of `swift test` until it says that the build is complete. A run that never says so is all
    /// build, as fail-before itself takes it to be.
    case build
    /// A run of `swift test` after it said that the build is complete.
    case tests
    /// `swift test list`: the listing of the tests.
    case list
    /// Any other command.
    case other
    /// The time in which no command ran.
    case leftOver
  }

  public struct Part: Codable, Sendable, Equatable {
    public var name: Name
    public var seconds: Double
  }

  public static let currentSchema = "telltale.failBeforeTimes/0"

  public var schema = FailBeforeTimes.currentSchema
  public var parts: [Part]
  /// From the start of the check to just before this was written, in seconds.
  public var whole: Double

  public func json() throws -> Data {
    let encoder = JSONEncoder()
    encoder.outputFormatting = [.prettyPrinted, .sortedKeys, .withoutEscapingSlashes]
    return try encoder.encode(self) + Data("\n".utf8)
  }
}

/// Notes how long each command the tool starts takes, while it is `Shell.clock`, and puts the parts of a
/// run together from that (`times(at:)`).
public final class CommandClock: @unchecked Sendable {
  public typealias Instant = ContinuousClock.Instant

  public let start: Instant
  private let lock = NSLock()
  private var spans: [(name: FailBeforeTimes.Name, seconds: Double)] = []

  public init(start: Instant = .now) {
    self.start = start
  }

  /// What a command is, by the name of its executable and its first arguments. A run of the tests is
  /// `build`: it is split by `ran`.
  static func name(of executable: String, _ arguments: [String]) -> FailBeforeTimes.Name {
    switch URL(fileURLWithPath: executable).lastPathComponent {
    case "git":
      // The subcommand is the first argument that is no option: `-c` takes a value.
      var rest = arguments[...]
      while let first = rest.first, first.hasPrefix("-") { rest = rest.dropFirst(first == "-c" ? 2 : 1) }
      return ["clone", "checkout"].contains(rest.first ?? "") ? .clone : .git
    case "swift":
      if arguments.starts(with: ["package", "describe"]) { return .describe }
      if arguments.starts(with: ["test", "list"]) { return .list }
      return arguments.first == "test" ? .build : .other
    default:
      return .other
    }
  }

  /// Whether a command is a run of the tests, whose output is to be watched for the line that says the
  /// build is complete.
  public func timesBuild(_ executable: String, _ arguments: [String]) -> Bool {
    Self.name(of: executable, arguments) == .build
  }

  /// The line SwiftPM writes, whole, when the build is complete, as fail-before reads it.
  public static func saysBuildComplete(_ line: String) -> Bool {
    line.withoutColour.wholeMatch(of: #/Build complete!( \(.*\))?/#) != nil
  }

  /// The same test, of a line as bytes, without the line feed. It is made as text only if it can pass:
  /// a line without a colour code passes only if it holds the words as they are.
  @Sendable public static func saysBuildComplete(_ line: UnsafeBufferPointer<UInt8>) -> Bool {
    guard let base = line.baseAddress, !line.isEmpty else { return false }
    let holdsTheWords = completeWords.withUnsafeBytes { words in
      memmem(base, line.count, words.baseAddress, words.count) != nil
    }
    guard holdsTheWords || memchr(base, 0x1B, line.count) != nil else { return false }
    return saysBuildComplete(String(decoding: line, as: UTF8.self))
  }

  private static let completeWords = Array("Build complete!".utf8)

  /// Notes a command that ran from `begun` to `ended`. For a run of the tests, `built` is when it said
  /// that the build was complete, if it did.
  public func ran(_ executable: String, _ arguments: [String], from begun: Instant, to ended: Instant, built: Instant? = nil) {
    let name = Self.name(of: executable, arguments)
    var noted: [(FailBeforeTimes.Name, Double)] = []
    if name == .build, let built, built >= begun, built <= ended {
      noted = [(.build, Self.seconds(built - begun)), (.tests, Self.seconds(ended - built))]
    } else {
      noted = [(name, Self.seconds(ended - begun))]
    }
    lock.lock()
    defer { lock.unlock() }
    spans += noted.map { (name: $0.0, seconds: $0.1) }
  }

  /// The parts so far, and the whole up to `end`. Commands of one kind that ran one after the other are
  /// one part. Each time is rounded to a thousandth of a second, and what is left over is the whole
  /// less the parts, as rounded, so that they sum to the whole. It is never below zero: if rounding the
  /// parts made them more than the whole, by a thousandth for each part at most, it is zero.
  public func times(at end: Instant = .now) -> FailBeforeTimes {
    lock.lock()
    let spans = self.spans
    lock.unlock()
    var parts: [FailBeforeTimes.Part] = []
    var sums: [Double] = []
    for span in spans {
      if let last = parts.last, last.name == span.name {
        sums[sums.count - 1] += span.seconds
      } else {
        parts.append(.init(name: span.name, seconds: 0))
        sums.append(span.seconds)
      }
    }
    for index in parts.indices { parts[index].seconds = Self.rounded(sums[index]) }
    let whole = Self.rounded(Self.seconds(end - start))
    let leftOver = Self.rounded(max(0, whole - parts.reduce(0) { $0 + $1.seconds }))
    return FailBeforeTimes(parts: parts + [.init(name: .leftOver, seconds: leftOver)], whole: whole)
  }

  static func seconds(_ duration: Duration) -> Double {
    Double(duration.components.seconds) + Double(duration.components.attoseconds) / 1e18
  }

  static func rounded(_ seconds: Double) -> Double {
    (seconds * 1000).rounded() / 1000
  }
}
