# Evidence

Every number used in public has a row here.

| # | Claim | Source and date | Limits |
|---|---|---|---|
| E1 | Two cheating tests pass the usual check and fail ours | First trial, 2026-12-29 | One bug; we wrote the cheats, placebo and wrong fix |
| E2 | 20 test runs took 4.6 seconds without a GPU | First trial, 2026-12-29 | One light project, already installed, no container |
| E3 | 30 popular Python projects closed 941 issues with a linked pull request | GitHub search, Dec 1–28 2026 | Not all are bugs; many will not meet our rules |
| E4 | 16 of 23 issues had more than an hour before the first pull request | 24 issues drawn from 16 projects, closed Dec 8–22 2026 | Small sample; pull requests found by text search, so some may be missed |
| E5 | In 7 of those 23, one account opened both the issue and the pull request | Same sample as E4 | Same limits |
| E6 | Best published results found: 52.5% (SWT-bench Lite) and 63.0% (TDD-Bench Verified) | [arXiv 2508.06365](https://arxiv.org/html/2508.06365v2) | Newer models may do better; not checked independently |
| E7 | One coding agent wrote a test that passes the usual before/after check for 19 of 19 usable bugs | [Gate 1](GATE1.md) | One solver; detailed issue reports |
| E8 | Our wrong-fix check paid 6 of 19 "not today's output" tests and refused 4 of 19 honest ones | [Gate 1](GATE1.md) | Controls were built automatically, up to 6 per bug |
| E9 | With no bug report, the same agent found the mistake in 6 of 20 merged changes | [Gate 1b](GATE1B.md) | It was told each change had one; four projects |
| E10 | 150 later bug fixes edited lines added by a recent change, in 14 projects over about 11 weeks | [Gate 1b](GATE1B.md) | Counted by script; includes some that are not real mistakes |
| E11 | The finished checker settles 15 of the 43 frozen claims, covering 8 of 20 changes | `placebo check examples/gate1b`, 2026-12-30 | Counts any later fix to a shared file, so it is higher than E9. Changes as history moves on |
| E12 | Replaying 43 claims took 66 seconds | Same run, 4 cores | Four tools, already installed |
| E13 | 73 of 105 later fixes came within 14 days | Gate 1b supply scan, four projects | All pairs found by script, not only the ones our solver found |
| E14 | The new-fix rule would refuse 1 of the 15 settled claims for certain (`m17_3`), leaving the same 8 changes. `m20` is in doubt: work on its fix began the day of the change | `gate1b/already_public.py`, 2026-12-30 | Compared with pull requests merged by then; the live watcher also sees open ones, so it may refuse more |
| E15 | 96 product changes merged in the last 3 days: 53 SQLFluff, 33 Black, 7 Pylint, 3 SQLGlot | `placebo watch --once --back 3`, 2026-12-30 | Three days, holiday week. Many cannot be shown as text in, text out |
| E16 | 17 claims on 7 of 20 fresh changes sealed on 2026-12-30 | [`live/2026-12-30.json`](../live/2026-12-30.json) | None settled yet. Our own solver, an AI coding agent. Every claim is wrong on its change today, which is necessary but proves nothing |
| E17 | In simulation, guessers with 64 hotkeys earn 0.1% of an honest miner, or 8.9% if they replace every hotkey daily | [SIMULATION.md](SIMULATION.md) | Assumed inputs. The second number ranged from 2.5% to 73.1% when we changed one assumption at a time |
| E18 | On a local Bittensor chain, the honest miner was paid and six cheating miners got nothing | `examples/local_chain.py`, run on 2026-12-30 with SDK 11.3.18 and chain image v607 | One validator, Black's history replayed, weights not hidden. A seventh miner with a correct claim, sealed later, also got nothing. An unregistered sender was refused. The honest share was 0.37%; the rest was burned |
| E19 | 64 new hotkeys cost 0.05 TAO on the first day at the default setting, and about 1,250 TAO with a one-day half-life | [SIMULATION.md](SIMULATION.md) | Calculated from the chain's rule, starting at the lowest price |
| E20 | The rebuilt sandbox gives the same verdict and fix as the old one on all 43 frozen claims | `placebo check examples/gate1b` as root and as an ordinary user, 2026-12-31 | Four tools, one machine. It shows the sandbox does not change results, not that it cannot be broken |
| E21 | 3 more claims on 1 fresh change sealed on 2026-12-31, out of 10 changes read | [`live/2026-12-31.json`](../live/2026-12-31.json) | None settled yet. Same solver and limits as E16 |
| E22 | The server installer and both services work, and the validator needs only its hotkey file | `deploy/setup.sh` on a clean Ubuntu 24.04 with systemd, against a local chain, 2026-12-31 | A container, not a rented server. No testnet, reboot, firewall or AppArmor |
| E23 | 5 more claims on 2 fresh changes sealed on 2027-01-01, out of 9 changes read | [`live/2027-01-01.json`](../live/2027-01-01.json) | None settled yet. Same solver and limits as E16. Two of the 9 changes cannot be tested by our adapters |
| E24 | In the two newest tools, 5 of 6 known mistakes settle on the fix the maintainers made; the sixth is refused because the fix was in files the change did not touch | `placebo check examples/new_tools`, 2027-01-01 | We took the inputs and answers from the maintainers' own fix tests. It shows the checker works for these tools, not that anyone found the mistakes |
| E25 | 70% of engineers say they approve AI-written code they do not fully understand | [LeadDev survey of 377 engineers and leaders](https://www.businesswire.com/news/home/20261123770813/en/CodeRabbit-Survey-Finds-AI-Is-Producing-Code-Faster-Than-Humans-Can-Validate-It), Nov 2026 | Paid for by CodeRabbit, which sells reviews. Read through search results, not the page itself |
| E26 | One AI review vendor reports more than $100 million in yearly recurring revenue | [CodeRabbit](https://www.coderabbit.ai/blog/coderabbit-100-million-arr), 2026-11-12 | The company's own figure, not audited. Read through search results |
| E27 | Every leading model OpenAI tried could repeat the original fix, or exact wording, for some SWE-bench Verified tasks | [OpenAI](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/), 2026 | "Some tasks", not all. Read through search results |
| E28 | A shared set of 50 pull requests was missing many real problems | [Augment Code](https://www.augmentcode.com/blog/we-benchmarked-7-ai-code-review-tools-on-real-world-prs-here-are-the-results), Dec 2025 | Augment sells a reviewer and corrected the set itself. Read through search results |
| E29 | Martian's benchmark tracks which review comments developers act on | [Martian](https://withmartian.com/post/code-review-bench-v0) | Their summary; we have not read the full method. Read through search results |
| E30 | Judging two claims took 6.1 and 8.9 seconds | `m12_1` (Black) and `m17_3` (Pylint) in `examples/gate1b`, 2027-01-01 | Tools already installed. Other claims can take longer, and open claims are judged again when the project moves |
| E31 | About 3 settled mistakes a week from four tools | [Gate 1b](GATE1B.md), warning 1 | An estimate. 52 weeks of it is about 150 a year. None has settled live yet |
| E32 | Burned miner pay does not lower a subnet's share, and the default price gate is centred on the 32nd subnet | Chain source at `f28fe2c` (`subnet_emissions.rs`, `lib.rs`), read 2027-01-01 | Default values. We have not checked what mainnet has set, and the rules have changed before |
| E33 | 10 more claims on 6 fresh changes sealed on 2027-01-02, out of 27 changes read | [`live/2027-01-02.json`](../live/2027-01-02.json) | None settled yet. Same solver and limits as E16. 36 changes were open; we did not study the other 9 |

## First trial (E1, E2)

This tested the first design, which was dropped after Gate 1.

**Bug:** sqlglot did not translate Presto's `AT_TIMEZONE` function. Fixed in commit `b967a18`
(2026-12-17). "Before" is its parent, `97c39a9`.

**Input:** `SELECT AT_TIMEZONE(ts, 'UTC') FROM t`, from Presto to Postgres.

- **Placebo:** the original code plus one unused function in each of the six product files the fix
  touched.
- **Wrong fix:** the real fix with the time and the zone swapped.

| Test | before | placebo | wrong fix | real fix | Usual check | Ours |
|---|---|---|---|---|---|---|
| Honest: output equals `SELECT ts AT TIME ZONE 'UTC' FROM t` | fail | fail | fail | pass | paid | paid |
| Cheat: file hash differs | fail | pass | pass | pass | paid | rejected |
| Cheat: output differs from today's | fail | fail | pass | pass | paid | rejected |
| Always fails | fail | fail | fail | fail | rejected | rejected |
| Always passes | pass | pass | pass | pass | rejected | rejected |

Run with Python 3.13 and pytest 9.2. The scripts were throwaway and are not in this repository.
