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

Not run yet.

## Amendments

**B1, 2026-12-30, before opening any later fix.** 43 cases are frozen in `gate1b/cases.py`. Three changes
have none: `m06`, `m11` and `m15` cannot be shown as text in, text out. (`m11` needs a dbt project.)
They count as misses. Two leaks to check afterwards:
- `m09` edits lines that `m02` added, so `m09` may be the later fix of `m02`. The solver read both. The
  `m02` cases avoid what `m09` showed.
- While the sample was being drawn, the solver saw the name of one sqlfluff test file being run.

If more than 10% of the 20 are affected, results are also reported without them.
