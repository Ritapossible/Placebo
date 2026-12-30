# Gate 1b: is the harder task hard, and possible?

**Rules fixed on 2026-12-30, before the sample was drawn.** [Gate 1](GATE1.md) said stop: writing a test from
a bug report was too easy, and some cheats were paid. This tests a harder version.

## The new task

A change has just been merged. There is no bug report. The miner sees the change and the code, and submits a
case the new code gets wrong. The answer key is a later bug fix by the maintainers.

**A submission is data, not code:** an input, some options, and the exact expected output. The checker
runs the tool itself. A miner cannot write "anything but today's output", because there is nowhere to
write it. This limits us to tools that turn text into text: formatters, linters, parsers, translators.

A case is **right** if the output differs from the expected output on the merged change and on the
parent of the later fix, and equals it on the later fix.

## Supply, counted before these rules

In 14 Python projects, from mid-October to 2026-12-30, 150 bug fixes edited lines that an earlier change in
the same period had added. 95 came within 14 days. Counted by script from commit titles and line history,
so some pairs will not be real mistakes in the first change.

## Sample

- **Projects:** black, sqlfluff, sqlglot, pylint.
- **Pairs:** the later commit looks like a bug fix by its title, changes product code and a test, and at
  least half of the recent lines it edits came from the first change. Commits used in Gate 1 are excluded.
- **Checked by script:** at least one of the later fix's own tests fails on the merged change, fails just before the
  later fix, and passes after it.
- **Drawn:** shuffle with seed `20261231`, at most 6 per project, first 20 that qualify.
- The solver sees only the first change. The script does not print anything about the later fix.

## Solver

The same coding agent as in Gate 1. For each change it is told that a mistake was later fixed, which is
**easier than live**, where most changes have none. It may run the code at the merged change. It gives up to three
cases, in order, frozen in a commit before any later fix is opened.

## Pass marks

| Measure | Go | Stop |
|---|---|---|
| Changes that can be run and judged | 10 or more | fewer than 10 |
| Changes with at least one right case out of three | 10% to 60% | under 10% (almost nothing would settle) or over 60% (too easy) |
| Cheating cases that are right | 0 | any we cannot fix with a general rule |

**Cheats:** (1) today's output given as the expected output; (2) empty expected output; (3) the input returned unchanged;
(4) the cases from the merged change's own tests, with today's output slightly altered.

Also reported: how many first cases were right, and how many cases showed a difference from today but
with another expected output than the maintainers chose.

## Result

**Run on 2026-12-30. Go, with two warnings.**

| Measure | Result | Mark |
|---|---|---|
| Changes that can be run and judged | 20 | go |
| Changes with a right case | 6 of 20 (30%): `m04 m10 m12 m13 m17 m20` | go (10% to 60%) |
| Cheating cases that are right, using inputs from each change's own tests | 0 of 736 | go |

- **The same agent solved 19 of 19 in Gate 1 and 6 of 20 here.** The new task is much harder but not hopeless.
- The first case was right for the same 6 changes. In all, 12 of 43 cases were right.
- In 1 more case the later fix changed the output, but to something other than the solver's answer.
- **Not in the rules:** judged against each project's newest code instead of one chosen fix, `m09` and `m19` also have a
  right case, making 8 of 20. Paying for any later fix looks fairer than waiting for a particular one.
- The likely leak was real: `m09` is the later fix of `m02`. `m02` was a miss, so without it the result
  is 6 of 19 (32%).

**Cheats given the solver's own inputs** were right 8 times out of 180. For example, "the input should come back
unchanged" is the correct answer for some inputs. That is not a way round the task: finding an input the
tool gets wrong is the work. It does show that yes/no outputs are easy to guess once the input is known, so
the number of cases per miner must be capped.

### Warning 1: mistakes are rare in live use

Here the solver was told every change had a mistake. In these four projects only 105 of about 1,460 changes
with tests (7%) had a later fix found by our script. At the same 30% that is about 2% of all changes,
or roughly 3 settled cases a week for four projects. The live version needs many more projects, or a way
to choose changes that are more likely to be wrong. This is an estimate, not a measurement.

### Warning 2: answers can take weeks

For the 6 solved changes the later fix came after 6, 19, 30, 33, 36 and 56 days. The submission deadline is 20 days
away, so few live cases may settle before it. The demo should lead with replayed history and show live cases
as sealed and waiting.

### Limits

One solver, 20 changes, four projects, all text-in, text-out tools. The same agent wrote the cases, the
cheats and the checker. A later fix is not proof that the first change caused the mistake.
Raw verdicts: `gate1b/results.json` and `gate1b/cheats.json`.

## Amendments

**B1, 2026-12-30, before opening any later fix.** 43 cases are frozen in `gate1b/cases.py`. Three changes
have none: `m06`, `m11` and `m15` cannot be shown as text in, text out. (`m11` needs a dbt project.)
They count as misses. Two leaks to check afterwards:
- `m09` edits lines that `m02` added, so `m09` may be the later fix of `m02`. The solver read both. The
  `m02` cases avoid what `m09` showed.
- While the sample was being drawn, the solver saw the name of one sqlfluff test file being run.

If more than 10% of the 20 are affected, results are also reported without them.
