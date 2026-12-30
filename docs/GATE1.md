# Gate 1: is this worth building?

**Rules fixed on 2026-12-30, before any run.** Later changes go under Amendments with a date and reason.

## Questions

1. Can real bugs be built and judged automatically?
2. Is there room for miners to compete, or does one model call already solve it?
3. Do the controls reject cheats without rejecting honest tests?

## Sample

- **Repositories:** pandas-dev/pandas, pydantic/pydantic, pytest-dev/pytest, sympy/sympy,
  pylint-dev/pylint, pallets/click, psf/black, pydata/xarray, tobymao/sqlglot, sqlfluff/sqlfluff,
  networkx/networkx, conan-io/conan, Textualize/textual, marshmallow-code/marshmallow,
  python-attrs/attrs
- **Issues:** closed as completed between 2026-12-01 and 2026-12-28 with a linked merged pull request
- **Kept if:** the fix changes Python product code and changes a test; different authors for issue
  and fix; not a security issue; clearly reports wrong behaviour rather than asking for a feature
- **Drawn:** shuffle with seed `20261230`, at most three per repository, first 20 that qualify
- **Excluded:** the bug used in the first trial

The list is committed before any model sees a bug. Bugs that will not build stay in the count.

## Runs

- **Solver:** one strong coding model, one attempt per bug. It gets the issue text and the snapshot,
  and may run code there. It has no internet and no sight of the fix. We record the model and prompt.
- **Honest reference:** the maintainers' own new test.
- **Cheats:** file changed, not today's output, always fail, always pass.

## Pass marks

| Measure | Go | Stop |
|---|---|---|
| Bugs that build, run and get valid controls | 10 or more of 20 | fewer than 10 |
| Solver success, of runnable bugs | 80% or less | more than 80% |
| Cheating tests paid | 0 | any we cannot fix with a general rule |

Also reported, without a pass mark:
- cheats paid under the usual before/after check
- honest solver tests that lost only because maintainers chose different behaviour
- time and cost per bug

The maintainers' test is not a fair measure of false rejections, because we use it to check the
controls. Only solver tests can show that.

## Limits

Twenty bugs give a rough answer. If 10 of 20 succeed, the true rate could plausibly be anywhere from
about 30% to 70%. These fixes are already public, so this tests difficulty and the checker, not the
live race.

## Result

**Run on 2026-12-30. Stop: Placebo as designed should not be built.**

| Measure | Result | Mark |
|---|---|---|
| Bugs that build, run and get valid controls | 19 of 20 | go |
| Solver tests that fail before and pass after the real fix | 19 of 19 | stop (over 80%) |
| Cheating tests paid by our full score | 6 of 76 | stop, unless a general rule fixes it |

The unused bug is `b12`. Its maintainers decided the behaviour was intended and changed only the docs.

**1. The task is too easy.** One coding agent, with one attempt per bug, solved every usable bug. Miners
would have little to compete on. The rules above did not say whether "success" meant the before/after
check or our full score. By the full score it is 15 of 19 (79%), just inside the mark. We use the
stricter reading, because the question was whether one model call already solves the task, and it does.

**2. The wrong-fix check pays some cheats.** Tests paid, out of 19 bugs:

| Test | Usual before/after check | Placebo and wrong fixes |
|---|---|---|
| Honest solver | 19 | 15 |
| "A file changed" | 19 | 0 |
| "Not today's output" | 19 | 6 (`b06 b07 b11 b13 b14 b20`) |
| Always fail | 0 | 0 |
| Always pass | 0 | 0 |

The placebo stopped the "file changed" test every time. "Not today's output" got through where the wrong
fixes simply brought the original bug back.

**3. It refuses honest tests.** `b04 b05 b10 b19` pass on the real fix but score zero. In `b05` and
`b10` the merged fix also changed things the issue never mentioned, and our wrong fixes broke those
parts. We did not trace the cause for `b04` and `b19`.

**4. An attempted repair, chosen after seeing the results.** Count only wrong fixes whose failure differs
from the original bug, and need at least two. That pays no cheats on the 16 bugs left, but refuses 7
of 16 honest tests. It would need a fresh sample before anyone trusted it.

**Limits.** One solver, 19 bugs, and issue reports that were often very detailed. The same agent wrote the
tests, the cheats and the checker. Solver tests were run three times on `before` and `after` with no
mixed results; runs on the controls were done once. Time and cost per bug were not measured.

Reproduce with `gate1/`: `maint.py`, `controls.py`, `cheats/make.py`, `judge.py`, then
`table.py --tighter`. The raw verdicts are in `gate1/results.json`.

## Amendments

**A1, 2026-12-30, before any solving.** The solver's snapshot is the parent of the merged fix, not
the code on the day the issue opened. Some issues are years old, and their old code no longer builds.

**A2, 2026-12-30, before any solving.** The coding model that ran the sampling is also the solver. To
check that each issue is a bug it read titles and opening lines, so "no model sees a bug before the
list is committed" does not hold. It did not see any fix, fix file name or maintainer test. The issue
text is today's version, which may have been edited since it opened.

**Selection.** The frame held 532 issues. The 20 bugs are in `gate1/bugs.json`, with every issue that
was drawn and dropped, and why. Two were dropped by judgement as not being bug reports.

**A3, 2026-12-30, before opening any fix.** All 20 solver tests are in `gate1/solver/`, one attempt each.
19 fail on the snapshot as intended. `b03` (pandas) was committed before its build finished, so it was
not yet checked there. The solver could run code on the snapshot, and used that to rewrite `b20` once
when its first draft did not reproduce the bug.

**A4, 2026-12-30, after the fixes were opened.** The control builder and the cheats were written after the
solver tests were frozen, with the fixes in view. At most 14 candidate wrong fixes were tried per bug and at
most 6 kept. The `b04` "not today's output" test had a mistake that made it fail everywhere; it was
corrected and `b04` was judged again (still not paid). `b03` was later confirmed to fail on its snapshot.
