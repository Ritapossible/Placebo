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

Not run yet.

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
