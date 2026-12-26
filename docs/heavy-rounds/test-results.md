# Test results, Dec 26 2026

Patch applied to a clean copy of main (7eb40bc); identical to the local branch (294123a). Run with Python 3.12.3 and Node v20.20.2, the versions the workflows use.

```
checks.yml (new, on pull requests)
$ python -m pytest -q
226 passed in 22.17s
$ npx vitest run
 Test Files  36 passed (36)
      Tests  549 passed | 4 skipped (553)
$ live-card contract on the recorded card
      Tests  10 passed (10)
$ npm run build (type check and build)
✓ built in 2.50s

update.yml (production, on main)
$ its card tests
 Test Files  13 passed (13)
      Tests  230 passed (230)

Do the new checks catch the original faults? Production code put back to main, tests kept:
$ python -m pytest -q
9 failed, 217 passed in 18.69s
$ npx vitest run
      Tests  16 failed | 533 passed | 4 skipped (553)
 FAIL  src/lib/nextrain.test.ts > headline semantics > two disjoint heavy windows in one event: the one that outranks the other is named, not the firs
 FAIL  src/lib/option-b.test.ts > PR #12 final refinement > Going outside: the next six hours, its window clipped there (Nov 30; the gear thresholds a
 FAIL  src/lib/outside-windows.test.ts > Going outside: every protection window in six hours > Dec 26, 9:02 AM: boots, a jacket in the lull, boots aga
 FAIL  src/lib/outside-windows.test.ts > Going outside: every protection window in six hours > a step up or down is its own window; Sandbags hours rea
 FAIL  src/lib/outside-windows.test.ts > Going outside: every protection window in six hours > the card shows them in order, and never joins the two b
 FAIL  src/lib/outside-windows.test.ts > Going outside: every protection window in six hours > the same rung after a dry lull is a second window
 FAIL  src/lib/peaks.test.ts > Dec 26 2026, 9:02 AM > barrier advice lasts through the later round, and stays conditional and unvalidated
 FAIL  src/lib/peaks.test.ts > Dec 26 2026, 9:02 AM > finds both rounds; neither measure set wins, so neither is the heaviest
 FAIL  src/lib/peaks.test.ts > Dec 26 2026, 9:02 AM > no part of the card calls the burst the heaviest, and each names the later round
 FAIL  src/lib/peaks.test.ts > comparing rounds > a burst that outdoes the later round on every measure is the heaviest; the advice still covers the l
 FAIL  src/lib/peaks.test.ts > comparing rounds > a later round that outdoes the burst is the one called heaviest
 FAIL  src/lib/peaks.test.ts > comparing rounds > a later round under the heavy median still counts, on the runs' shares alone
 FAIL  src/lib/peaks.test.ts > comparing rounds > a one-hour dip inside model blocks is not a break; an hour the radar shows easing is
 FAIL  src/lib/peaks.test.ts > comparing rounds > ties and disagreements have no heaviest; missing measures are not compared
 FAIL  src/lib/peaks.test.ts > comparing rounds > validated local risk keeps its own instruction, through the later round too
 FAIL  src/lib/today.test.ts > Today First (PR B): one forecast state > Nov 18 regression: heavy band, hero and flood row describe the same storm
 Test Files  5 failed | 31 passed (36)
⎯⎯⎯⎯⎯⎯ Failed Tests 16 ⎯⎯⎯⎯⎯⎯⎯

$ git diff --stat main -- rainwatch config.toml   (production engine)
 rainwatch/card.py | 4 +++-
 1 file changed, 3 insertions(+), 1 deletion(-)
```
