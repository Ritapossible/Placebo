# Mechanism

Settlement (steps 5 and 6) is built: see `placebo/checker/`. The rest is design. Numbers marked *(provisional)* will be
set by simulation before Gate 2.

## One round

1. **Open.** The validator sees a change merged into an allowed project. It must touch product code.
2. **Ask.** It sends every miner the project name and the commit.
3. **Seal.** Within 6 hours *(provisional)* a miner sends up to three seals. A seal is a hash of the claim, the miner's
   hotkey and a random salt.
4. **Reveal.** After the window closes, miners send the claims and salts to the validator. It checks the format and that each claim
   is wrong on the merged change. Claims stay private until they settle or expire.
5. **Watch.** As the project moves on, the validator runs open claims against newer versions.
6. **Settle.** When a claim turns right, the validator finds the commit that did it and applies the rules below.
7. **Publish.** Settled and expired claims are published with their verdicts, and weights are updated.

## A claim

| Field | Meaning |
|---|---|
| `tool` | One of the allowed tools |
| `change` | The merged commit |
| `input` | Text given to the tool |
| `settings` | Options from a fixed list for that tool |
| `expected` | The exact output it should give |

Claims are data, not code. That is why this only covers tools that turn text into text: formatters, linters, parsers and
translators. Today: Black, SQLFluff, SQLGlot and Pylint.

## Settlement rules

| Result | When |
|---|---|
| `settled` | All rules below hold. The only result that pays |
| `open` | No version so far gives the expected output |
| `no_mistake` | The merged change already gave the expected output |
| `unlinked` | It was fixed, but in files the merged change did not touch |
| `flickers` | It was right on a commit before the fix, so the fix proves nothing |
| `unsteady` | The tool gave different answers, or none in time |
| `unjudged` | A version of the tool does not work in our environment. Nobody gains or loses |
| `invalid` | Breaks the format rules |

To settle, a claim must be wrong on the merged change, right at the end of the 60-day window *(provisional)* or on the
newest version if sooner, and wrong on the placebos in between. The commit where it turns right must change a Python file that the merged
change also touched.

**Placebos** are real commits between the merged change and the fix. The search for the fix visits some, and we add up to
three more, spread out. We do not check every one, so a very short flicker can be missed.

**Not built yet:** the fix must also be new. If its pull request was already open when the claim was sealed, the claim is
dropped, because the answer may have been copied.

## Rewards *(provisional)*

- **One pot per fix, not per claim.** Every claim settled by the same later commit competes for one pot.
- **The earliest seal takes the pot.** Ties are split. Splitting it among all finders would reward running many hotkeys.
- **Accuracy matters.** A miner's total is multiplied by the share of its closed claims that settled. This makes guessing costly.
- **Recent work counts more.** Totals fade over time *(half-life to be simulated)*.
- **When nothing has settled,** the unearned share goes to the subnet owner's slot to be burned, not to miners.
  How to do this in SDK 11 still needs checking.

Weights use the chain's commit-reveal so other validators cannot copy fresh ones.

## Useful before the proof arrives

A project wants to hear about a mistake now, but proof can take weeks. At reveal we can already show that a claim is well formed, that
the tool really gives that output, and how often this miner has been right before. Such a claim is labelled
**unproven** until it settles.

## Known limits

- **Finds are rare.** By our estimate about 7% of changes with tests got a later fix within our sample period.
- **Proof is slow.** The changes solved in Gate 1b were fixed 6 to 56 days later.
- **Exact output is strict.** A miner can spot a real mistake and lose by writing the output slightly differently from
  the maintainers. In Gate 1b, 1 of 43 cases lost to a fix that changed the output to something else.
- A mistake that is never fixed never settles.
- We measure agreement with the maintainers, not absolute truth.
- "Same file" is a loose link. The later fix may repair something older than the merged change.
