import Foundation

/// How a command ended.
public struct CommandResult: Sendable, Equatable {
  /// The exit status, or 128 plus the signal that ended the command.
  public let status: Int32
  public let timedOut: Bool
  public let seconds: Double

  public var succeeded: Bool { status == 0 && !timedOut }
}

public struct CommandFailure: Error, CustomStringConvertible {
  public let description: String
}

public enum Shell {
  /// Variables of the user's environment that no command started here gets,
  /// because each would move what git or the build reads or writes to
  /// somewhere this run does not look: another repository, index or object
  /// store, a diff with other options, history without its replacements, or
  /// a build folder of the user's choosing.
  static let notInherited: Set<String> = [
    "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_NAMESPACE", "GIT_DIFF_OPTS", "GIT_EXTERNAL_DIFF", "GIT_NO_REPLACE_OBJECTS", "GIT_REPLACE_REF_BASE",
    "GIT_CONFIG_COUNT", "GIT_CONFIG_PARAMETERS", "SWIFTPM_BUILD_DIR",
  ]

  /// Where the time of each command started here is noted, if anywhere. It is bound for the length of a
  /// check with `Shell.$clock.withValue`, and is then told of every command `run` starts, those of
  /// `capture` included.
  @TaskLocal public static var clock: CommandClock?

  /// The time limit of the check, if it has one. It is bound for the length of a check with
  /// `Shell.$limit.withValue`, and holds every command `run` starts, those of `capture` included.
  @TaskLocal public static var limit: TimeLimit?

  /// Runs a command to its end, with what it prints written to files.
  ///
  /// With a `clock`, its time is noted there. For a run of the tests, both files are read while it runs,
  /// on a thread of their own (`LineWatch`), for the line that says the build is complete: what is noted
  /// is when that line was seen, to within the time between two looks at the files. The loop that waits
  /// for the command and holds its time limit does the same work whether a clock is there or not.
  ///
  /// The command gets a session of its own, and whatever it starts is in that session, in process groups
  /// of their own too. It starts with no signal held back and with SIGTERM's own effect, whatever this
  /// thread holds back or this process ignores. After `timeout` seconds every process of the session is
  /// asked to stop, and what is left of them `grace` seconds later is killed. When the command has ended by
  /// itself, whatever is left of its session is killed at once, so no child of a build or a test run keeps
  /// writing after this returns.
  ///
  /// With a `limit`, the command ends in the same way at the earlier of the two times, and is not started if
  /// the limit has passed. If it is the limit that ends it or keeps it from starting, this throws
  /// `TimeLimit.Reached`, so that it is never taken for the command's own timeout or failure. A command that has
  /// ended by itself when it is next looked at keeps its result, also where the limit came since the look before.
  ///
  /// Nothing is read through a pipe, so a child that holds its output open
  /// cannot keep this waiting.
  ///
  /// Not stopped are a child that starts a session of its own, one that belongs to another user, and one that
  /// the system cannot end within some seconds of killing it.
  ///
  /// - Parameters:
  ///   - output: where standard output goes.
  ///   - errors: where standard error goes. With nil, it goes to `output`.
  public static func run(
    _ executable: String, _ arguments: [String], in directory: URL, output: URL, errors: URL? = nil,
    environment: [String: String] = [:], timeout: TimeInterval, grace: TimeInterval = 10
  ) throws -> CommandResult {
    let left = try Self.limit?.left() ?? .infinity
    // Which of the two comes first is settled here, and not by which is seen first to have passed.
    let (allowed, limitComesFirst) = (min(timeout, left), left < timeout)
    let begun = ContinuousClock.now
    let clock = Self.clock
    let watch = clock.map { $0.timesBuild(executable, arguments) } == true
      ? LineWatch(files: [output] + (errors.map { [$0] } ?? []), test: CommandClock.saysBuildComplete) : nil
    var actions: posix_spawn_file_actions_t?
    posix_spawn_file_actions_init(&actions)
    defer { posix_spawn_file_actions_destroy(&actions) }
    let flags = O_WRONLY | O_CREAT | O_TRUNC
    posix_spawn_file_actions_addopen(&actions, 0, "/dev/null", O_RDONLY, 0)
    posix_spawn_file_actions_addopen(&actions, 1, output.path, flags, 0o644)
    if let errors {
      posix_spawn_file_actions_addopen(&actions, 2, errors.path, flags, 0o644)
    } else {
      posix_spawn_file_actions_adddup2(&actions, 1, 2)
    }
    posix_spawn_file_actions_addchdir_np(&actions, directory.path)

    var attributes: posix_spawnattr_t?
    posix_spawnattr_init(&attributes)
    defer { posix_spawnattr_destroy(&attributes) }
    var (none, term) = (sigset_t(), sigset_t())
    sigemptyset(&none)
    sigemptyset(&term)
    sigaddset(&term, SIGTERM)
    posix_spawnattr_setsigmask(&attributes, &none)
    posix_spawnattr_setsigdefault(&attributes, &term)
    posix_spawnattr_setflags(&attributes, Int16(POSIX_SPAWN_SETSID | POSIX_SPAWN_SETSIGMASK | POSIX_SPAWN_SETSIGDEF))

    var argv: [UnsafeMutablePointer<CChar>?] = ([executable] + arguments).map { strdup($0) }
    argv.append(nil)
    defer { argv.forEach { free($0) } }
    let inherited = ProcessInfo.processInfo.environment.filter { !Self.notInherited.contains($0.key) }
      .merging(environment) { _, given in given }
    var envp: [UnsafeMutablePointer<CChar>?] = inherited.map { strdup("\($0)=\($1)") }
    envp.append(nil)
    defer { envp.forEach { free($0) } }

    var pid: pid_t = 0
    let start = Date()
    let spawned = posix_spawn(&pid, executable, &actions, &attributes, argv, envp)
    guard spawned == 0 else {
      throw CommandFailure(description: "could not start \(executable): \(String(cString: strerror(spawned)))")
    }
    watch?.start()

    // This loop is the same with a watch and without: the watch reads on its own thread.
    //
    // The command's end is noticed and its status left where it is, until the rest of its session is dead. Until
    // then its id, which is the session's, is given to no other process.
    var ended: (instant: ContinuousClock.Instant, seconds: Double)?
    var killAt: Date?
    while true {
      if ended == nil {
        var info = siginfo_t()
        let waited = waitid(P_PID, id_t(pid), &info, WEXITED | WNOHANG | WNOWAIT)
        if waited == 0 && info.si_pid == pid { ended = (.now, Date().timeIntervalSince(start)) }
        if waited == -1 && errno != EINTR {
          let lost = errno
          killSession(of: pid)
          _ = watch?.finish(ended: .now)
          throw CommandFailure(description: "lost track of \(executable): \(String(cString: strerror(lost)))")
        }
      }
      let now = Date()
      if let deadline = killAt {
        // Its children have the same time to stop as it has, also where it stops first.
        if ended != nil && processes(ofSession: pid).isEmpty { break }
        if now >= deadline {
          killSession(of: pid)
          if ended != nil { break }
        }
      } else if ended != nil {
        break
      } else if now.timeIntervalSince(start) >= allowed {
        for process in processes(ofSession: pid) { kill(process, SIGTERM) }
        killAt = now.addingTimeInterval(grace)
      }
      usleep(50_000)
    }
    killSession(of: pid)
    var status: Int32 = 0
    while waitpid(pid, &status, 0) == -1 && errno == EINTR {}
    let signal = status & 0x7f
    let code = signal == 0 ? (status >> 8) & 0xff : 128 + signal
    let result = CommandResult(status: code, timedOut: killAt != nil, seconds: ended!.seconds)
    // What is left in the files is read after the command's end, which is noted before it.
    let built = watch?.finish(ended: ended!.instant)
    clock?.ran(executable, arguments, from: begun, to: ended!.instant, built: built)
    if killAt != nil && limitComesFirst, let limit = Self.limit { throw limit.reached() }
    return result
  }

  /// The processes of a session that still run. One that has ended and waits for its parent to take its status is
  /// none of them: the system gives its session no more.
  static func processes(ofSession session: pid_t) -> [pid_t] {
    var ids = [pid_t](repeating: 0, count: 1024)
    while true {
      let count = Int(proc_listallpids(&ids, Int32(ids.count * MemoryLayout<pid_t>.stride)))
      // A list that fills all the room there is may have been cut.
      if count < ids.count { return ids.prefix(max(0, count)).filter { $0 > 0 && getsid($0) == session } }
      ids = [pid_t](repeating: 0, count: ids.count * 2)
    }
  }

  /// Kills every process of a session, and looks again until none is left, since one can start another while this
  /// looks. It gives up after some seconds: a process that the system holds cannot be ended.
  private static func killSession(of session: pid_t) {
    for _ in 0..<500 {
      let left = processes(ofSession: session)
      if left.isEmpty { return }
      for process in left { kill(process, SIGKILL) }
      usleep(10_000)
    }
  }

  /// Takes the bytes of a file as they come, in pieces cut anywhere, and finds the first whole line that
  /// passes a test. A line is looked at without the line feed at its end, and without a carriage return
  /// before it.
  ///
  /// A line longer than `longest` bytes is not looked at, however its bytes come: what was taken of it
  /// is dropped, and nothing is taken for a line again until its end has come. No line looked for is
  /// that long.
  struct LineScan {
    static let longest = 65_536
    let test: (UnsafeBufferPointer<UInt8>) -> Bool
    /// What came after the last line end, while the line it begins is not too long.
    private var rest: [UInt8] = []
    /// Whether what comes is of a line too long to be looked at, until its end.
    private(set) var skipping = false

    init(test: @escaping (UnsafeBufferPointer<UInt8>) -> Bool) {
      self.test = test
    }

    /// Takes the bytes that follow those taken before, and says whether a whole line that passes the test
    /// was among them. With `atTheEnd`, nothing more will come, and what is after the last line end is a
    /// line too.
    mutating func take(_ bytes: UnsafeBufferPointer<UInt8>, atTheEnd: Bool = false) -> Bool {
      var from = 0
      while from < bytes.count {
        let tail = UnsafeBufferPointer(rebasing: bytes[from...])
        guard let found = memchr(tail.baseAddress!, Int32(UInt8(ascii: "\n")), tail.count) else { break }
        let end = from + (UnsafeRawPointer(found) - UnsafeRawPointer(tail.baseAddress!))
        let line = UnsafeBufferPointer(rebasing: bytes[from..<end])
        defer { from = end + 1 }
        if skipping {
          skipping = false
          continue
        }
        if rest.isEmpty {
          if looksAt(line) { return true }
        } else {
          rest.append(contentsOf: line)
          let whole = rest
          rest.removeAll(keepingCapacity: true)
          if whole.withUnsafeBufferPointer({ looksAt($0) }) { return true }
        }
      }
      if !skipping && from < bytes.count {
        if rest.count + (bytes.count - from) > Self.longest {
          rest.removeAll()
          skipping = true
        } else {
          rest.append(contentsOf: UnsafeBufferPointer(rebasing: bytes[from...]))
        }
      }
      guard atTheEnd else { return false }
      defer { (rest, skipping) = ([], false) }
      return !skipping && rest.withUnsafeBufferPointer { looksAt($0) }
    }

    private func looksAt(_ line: UnsafeBufferPointer<UInt8>) -> Bool {
      guard line.count <= Self.longest else { return false }
      let ending = line.last == UInt8(ascii: "\r") ? line.count - 1 : line.count
      return test(UnsafeBufferPointer(rebasing: line[..<ending]))
    }
  }

  /// Follows files that a command is writing, on a thread of its own, for the first whole line that
  /// passes a test, and notes when it saw it.
  ///
  /// Between threads: the files, what was read of them and the scans are the watching thread's own, and
  /// no other thread touches them. The only state that two threads share is `ending` and `seen`, and
  /// both are read and written with `lock` held. `finish` sets `ending` and then waits on `done`, which
  /// the watching thread signals as the last thing it does, so after `finish` has returned that thread
  /// touches nothing of this any more. `test` is called on the watching thread only.
  final class LineWatch: @unchecked Sendable {
    typealias Instant = ContinuousClock.Instant
    /// How long the watching thread waits when a look found nothing new.
    static let pause: useconds_t = 20_000

    private let files: [URL]
    private let test: @Sendable (UnsafeBufferPointer<UInt8>) -> Bool
    private let lock = NSLock()
    private let done = DispatchSemaphore(value: 0)
    private var started = false
    /// When the command ended, once it has. Set by `finish`.
    private var ending: Instant?
    /// When the line was seen, if it was.
    private var seen: Instant?

    init(files: [URL], test: @escaping @Sendable (UnsafeBufferPointer<UInt8>) -> Bool) {
      self.files = files
      self.test = test
    }

    /// Starts the watching thread. The command must have been started, so that its files are there.
    func start() {
      lock.withLock { started = true }
      let thread = Thread { [self] in follow() }
      thread.name = "telltale line watch"
      thread.start()
    }

    /// Tells the watching thread that the command ended at `ended`, waits until it has read what is
    /// left, and returns when the line was seen: at `ended` at the latest, since it was written before.
    func finish(ended: Instant) -> Instant? {
      let running = lock.withLock {
        if ending == nil { ending = ended }
        return started
      }
      if running { done.wait() }
      return lock.withLock { seen.map { min($0, ended) } }
    }

    private func follow() {
      var descriptors: [Int32] = Array(repeating: -1, count: files.count)
      var scans = files.map { _ in LineScan(test: test) }
      var buffer = [UInt8](repeating: 0, count: 1 << 16)
      defer {
        for descriptor in descriptors where descriptor >= 0 { close(descriptor) }
        done.signal()
      }
      while true {
        // Taken before the look: if the command had ended by then, this look reads all it wrote.
        let last = lock.withLock { ending } != nil
        var readSome = false
        for index in files.indices {
          if descriptors[index] < 0 { descriptors[index] = open(files[index].path, O_RDONLY | O_CLOEXEC) }
          guard descriptors[index] >= 0 else { continue }
          while true {
            let count = buffer.withUnsafeMutableBytes { read(descriptors[index], $0.baseAddress, $0.count) }
            if count < 0 && errno == EINTR { continue }
            guard count > 0 else { break }
            readSome = true
            if buffer.withUnsafeBufferPointer({ scans[index].take(UnsafeBufferPointer(rebasing: $0[..<count])) }) {
              note()
              return
            }
          }
          if last, scans[index].take(UnsafeBufferPointer(start: nil, count: 0), atTheEnd: true) {
            note()
            return
          }
        }
        if last { return }
        if !readSome { usleep(Self.pause) }
      }
    }

    private func note() {
      let now = ContinuousClock.now
      lock.withLock { seen = now }
    }
  }

  /// Runs a short command and returns what it printed, as bytes. It throws
  /// if the command fails or takes longer than `timeout`.
  public static func captureData(
    _ executable: String, _ arguments: [String], in directory: URL, environment: [String: String] = [:],
    timeout: TimeInterval = 600, grace: TimeInterval = 10
  ) throws -> Data {
    let stem = FileManager.default.temporaryDirectory.appendingPathComponent("telltale-\(UUID().uuidString)")
    let output = stem.appendingPathExtension("out")
    let errors = stem.appendingPathExtension("err")
    defer {
      try? FileManager.default.removeItem(at: output)
      try? FileManager.default.removeItem(at: errors)
    }
    let result = try run(
      executable, arguments, in: directory, output: output, errors: errors, environment: environment,
      timeout: timeout, grace: grace)
    guard result.succeeded else {
      let said = (try? String(contentsOf: errors, encoding: .utf8)) ?? ""
      let command = ([URL(fileURLWithPath: executable).lastPathComponent] + arguments).joined(separator: " ")
      throw CommandFailure(
        description: "`\(command)` "
          + (result.timedOut ? "did not finish in \(Int(timeout)) s" : "ended with status \(result.status)")
          + ": " + said.trimmingCharacters(in: .whitespacesAndNewlines))
    }
    return try Data(contentsOf: output)
  }

  /// As `captureData`, read as text.
  public static func capture(
    _ executable: String, _ arguments: [String], in directory: URL, environment: [String: String] = [:],
    timeout: TimeInterval = 600, grace: TimeInterval = 10
  ) throws -> String {
    String(
      decoding: try captureData(
        executable, arguments, in: directory, environment: environment, timeout: timeout, grace: grace),
      as: UTF8.self)
  }

  /// The first file named `name` in the folders of `PATH`.
  public static func find(_ name: String) -> String? {
    let folders = (ProcessInfo.processInfo.environment["PATH"] ?? "/usr/bin:/bin").split(separator: ":")
    for folder in folders {
      let candidate = "\(folder)/\(name)"
      if FileManager.default.isExecutableFile(atPath: candidate) { return candidate }
    }
    return nil
  }
}

extension String {
  /// The text without terminal colour codes.
  var withoutColour: String {
    replacing(#/\u{1B}\[[0-9;]*[A-Za-z]/#, with: "")
  }

  /// The lines of the text, cut at every line feed and nowhere else, each
  /// without a carriage return at its end.
  ///
  /// `split(separator: "\n")` is not that: to Swift a carriage return and a
  /// line feed together are one character, which is not equal to "\n".
  var lines: [String] {
    utf8.split(separator: UInt8(ascii: "\n"), omittingEmptySubsequences: false).map { line in
      String(decoding: line.last == UInt8(ascii: "\r") ? line.dropLast() : line, as: UTF8.self)
    }
  }
}
