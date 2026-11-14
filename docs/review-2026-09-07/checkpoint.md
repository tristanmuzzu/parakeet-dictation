# Reliability audit and visual proposal

Baseline: b742a49; clean working tree at start. The user's current request confirms
Linux support; the old Windows-only installation runbook does not describe this port.

Finish conditions:
- Inspect capture, segmentation, worker/session lifecycle, delivery, commands and overlays.
- Reproduce material defects with isolated synthetic inputs and mocks; distinguish
  source findings from live microphone/desktop verification.
- Deliver a prioritized audit with fixes and remaining verification needs.
- Deliver an original interactive visual proposal and inspect its rendered states.

Scope: audit and design proposal. Do not replace the daily running app or deploy
the redesign. Preserve personal dictionaries, transcripts and live clipboard.

Completed:
- AUDIT.md records 13 reproduced defects/failure paths, additional source-only
  findings, prioritized repairs and native acceptance criteria.
- reproduce.py passed all baseline defect assertions; output is retained in
  reproduction-results.json. Synthetic audio and mocks only; no real model.
- All six existing test scripts passed (47 named test functions in source).
- concept.html implements six illustrative states plus Recent, My words and
  Settings. Chromium rendered desktop/narrow screenshots; 13 browser check
  groups passed, with no page/console errors. Includes processing cancellation,
  recovery insertion, keyboard navigation and mocked clipboard outcomes.
- Listening and recovery desktop images were visually inspected, as was the
  narrow panel layout. Final screenshot files and verification script retained.
- User clarified missed pastes occur in several apps. Exact live cause remains
  unproven: logs cannot distinguish successful injection from actual insertion.

Scope status: audit/proposal finish conditions met. Production repairs and real
microphone/native cross-app checks are future implementation work, described in
AUDIT.md. All changes are confined to docs/review-2026-09-07; runtime untouched.
Task-owned Chromium instances were closed. No live dictation process was launched.

If implementation is requested next: start with short-tail/context retention,
explicit per-segment outcomes and non-destructive text transformations, then
delivery outcomes and session cancellation. Turn audit defect assertions into
desired-behavior regression tests as each fix is made.
