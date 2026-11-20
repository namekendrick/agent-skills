# iOS feedback loops

The simulator's versions of Phase 1's loops. Prefer the repo's own commands wherever it has them: the stack's **Run** and **Rules** in the workflow contract, and any recipe doc they point to, already target the right simulator and keep logs out of your context. The raw commands below are the fallback. `<udid>` is the simulator the repo's scripts use; name another device only when the bug is about one.

## Loops, in roughly this order

1. **Failing unit test.** Logic in a package that builds for the Mac runs with `swift test --filter <test name>` in seconds, with no simulator. Code tied to UIKit or SwiftUI runs through the test command the stack's **Rules** name (the one its **Check** runs), narrowed to the one test (`xcodebuild … -only-testing:<Target>/<Suite>/<test>`).
2. **UI test repro.** A UI test that launches the app with the arguments that seed the failing state (whatever launch-argument contract the app has: fixtures, a starting route, fake services), drives to the bug by accessibility identifier, and asserts the user's exact symptom. Run only that test.
3. **Launch, trigger, read the log.** Launch with seed arguments (`xcrun simctl launch --terminate-running-process <udid> <bundle id> <args>`), trigger the code path with a deep link (`xcrun simctl openurl <udid> '<scheme>://…'`), then read the app's own log for the last few minutes and assert on the line that carries the symptom:

   ```sh
   xcrun simctl spawn <udid> log show --last 2m --style compact \
     --predicate 'subsystem == "<bundle id>"'
   ```

4. **Look at it.** When the symptom is visual, take a screenshot (`xcrun simctl io <udid> screenshot <file>.png`) and open it. For one view's rendering, a snapshot test of the view in the failing state makes the recorded image the red.
5. **Crash.** Reproduce with one of the loops above, then read the crash report the simulator leaves on the Mac: the newest `<app name>-*.ips` in `~/Library/Logs/DiagnosticReports/`.

## Non-deterministic bugs

Raise the reproduction rate before hypothesizing: repeat the test (`xcodebuild … -test-iterations 100 -run-tests-until-failure`), and run it under Thread Sanitizer (`swift test --sanitize=thread`, or `-enableThreadSanitizer YES` for `xcodebuild`), which turns many data races into a deterministic report.

## Instrumentation

Tag debug output with the Phase 4 prefix, as in `print("[DEBUG-a4f2] …")` or a `Logger` message starting with it. `xcrun simctl launch --console …` shows stdout as the app runs; `log show` with the predicate above finds the `Logger` lines afterward.

## Performance

Measure first. Wrap the slow span in signposts (`OSSignposter`) and compare intervals, or record a trace with Instruments from the command line:

```sh
xcrun xctrace record --template 'Time Profiler' --device <udid> --launch -- <path to the built .app>
```

Flags change between Xcode releases, so check `xcrun xctrace help record` first. Then bisect against the baseline.
