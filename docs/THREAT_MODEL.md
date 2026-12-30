# Threat model

Status key: **Shown** = worked in the first trial. **Designed** = not built. **Open** = no full answer.

## Miners faking a test

| Attack | Defence | Status |
|---|---|---|
| Detect that a file changed | Placebo changes the same files | Shown on one bug |
| Assert only "not today's output" | Wrong fixes change the output too | Shown on one bug |
| Always fail, or always pass | Must fail on some versions and pass on another | Shown on one bug |
| Pass at random | Repeated runs; mixed results are invalid | Designed |
| Pass after a certain date | All versions run at the same time | Designed |
| Check version number, commit or file dates | No git data, equal file dates, same version string in every copy | Designed |
| Inspect the shape of the source code | Several kinds of placebo edit | Open: a cleverer inspector may survive |
| Remember earlier runs | Fresh container for each run, shuffled order | Designed |
| Fake the test result or exit code | Runner outside the test process decides; plugins and `conftest.py` refused | Designed |

## Miners stealing answers

| Attack | Defence | Status |
|---|---|---|
| Copy the public fix or its test | Must be sealed before the first public sign of a fix | Designed |
| Copy another miner | Commitment includes the hotkey; reveal only after the window closes | Designed |
| Read a fix on a private branch or fork | We only see public signals | Open |
| Run many hotkeys with one solver | Fixed pot per task, near-identical tests share a slot | Open: grouping rule not chosen |

## Insiders

| Attack | Defence | Status |
|---|---|---|
| File a bug, then fix it yourself | Same-account pairs are dropped | Designed |
| The same with two accounts | Repository allowlist; fix must be merged by maintainers | Open |
| A maintainer who also mines | Watch for miners who win mostly on one repository | Open |

## Validators

| Attack | Defence | Status |
|---|---|---|
| Leak sealed tests | Validators hold only hashes until the window closes | Designed |
| Backdate a commitment | Signed log; anchoring its root on chain needs checking in v11 | Open |
| Favour one miner | Rounds are published and can be re-run; stake-weighted consensus limits outliers | Designed |
| Copy weights | Chain commit-reveal; fresh tasks change rankings | Designed |

## Hostile code

Tests are untrusted programs. Planned sandbox: no network, non-root, read-only code, limits on
memory, processes and time, no secrets in the environment, container destroyed after each run.
The validator's wallet never lives on a path the sandbox can reach.

Building the projects also runs their code. Images are built apart from the wallet, for allowlisted
repositories only.
