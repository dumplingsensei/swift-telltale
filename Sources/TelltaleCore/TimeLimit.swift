import Foundation

/// How long a whole check may take. While one is `Shell.limit`, every command the tool starts ends by it, and
/// none is started once it has passed.
///
/// It remembers that it was reached and what was being done then. Many errors of a command are turned into
/// something else on their way: into a reason, into another way to go on, into no coverage. So whether a check ran
/// out of time is asked of the limit, once, at the check's end, and does not rest on an error coming through.
public final class TimeLimit: @unchecked Sendable {
  /// What a command ends with that the limit ended, or that was not started since the limit had passed. It is not a
  /// `CommandFailure`, nor a result that timed out: it says nothing of the command.
  public struct Reached: Error, CustomStringConvertible {
    public let description: String
  }

  public let seconds: Int
  private let end: ContinuousClock.Instant
  private let lock = NSLock()
  private var startedSome = false
  private var doing = "the check began"
  /// What was being done when the limit was first met, or nil if it has not been.
  private var metWhile: String?

  /// - Parameter start: when the time began to count.
  public init(seconds: Int, from start: ContinuousClock.Instant = .now) {
    self.seconds = seconds
    end = start + .seconds(seconds)
  }

  /// Notes what the check does from here on, in words that can follow "while".
  func now(_ doing: String) {
    lock.withLock { self.doing = doing }
  }

  /// How many seconds are left for a command that is to be started. With none left, the limit is reached, and
  /// this throws.
  func left() throws -> TimeInterval {
    let left = CommandClock.seconds(end - .now)
    guard left > 0 else { throw reached() }
    lock.withLock { startedSome = true }
    return left
  }

  /// Notes that the limit was reached, and returns what to throw.
  func reached() -> Reached {
    lock.withLock { if metWhile == nil { metWhile = doing } }
    return Reached(description: reason!)
  }

  /// Throws if the limit was reached before, by an error that was turned into something else.
  func check() throws {
    if let reason { throw Reached(description: reason) }
  }

  /// Why the check ended, if the limit was reached; nil if it was not.
  public var reason: String? {
    lock.withLock {
      metWhile.map {
        startedSome
          ? "the time limit of \(seconds) s for this check was reached while \($0), so the check ended there"
          : "no time was left for this check, whose time limit was \(seconds) s, so nothing was built and no test was run"
      }
    }
  }
}
