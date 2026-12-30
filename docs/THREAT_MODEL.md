# Threat model

**Tested** = a test in `tests/` covers it. **Designed** = not built. **Open** = no full answer.

## Miners faking a claim

| Attack | Defence | Status |
|---|---|---|
| Send today's output as the answer | Must be wrong on the merged change | Tested: `test_cheat_todays_output` |
| "Anything but today's output" | Claims hold an exact output; there is nowhere to write a condition | Tested: `test_cheat_wrong_guess_that_only_differs_from_today` |
| Send an input that already works | Same rule as the first row | Tested: `test_cheat_known_good_input` |
| Claim credit for an unrelated later change | The fix must touch a file the merged change touched | Tested: `test_change_elsewhere_in_the_tool_is_not_paid`. Loose in tools with a few big files |
| Claim an answer that comes and goes | Must stay wrong on the placebos | Tested: `test_flicker_before_the_fix_is_refused`. We sample placebos, not all |
| Inputs with random or endless output | Two runs must agree; time limit | Tested: `test_random_output_is_refused`, `test_slow_input_is_stopped` |
| Profit from a version that is broken in our setup | Health check, then `unjudged` | Tested: `test_a_version_that_does_not_start_is_neither_a_win_nor_a_loss` |
| Flood us with guesses | Three claims per change, and wrong claims lower a miner's accuracy | Tested: `test_at_most_three_claims_per_change`, `test_misses_lower_pay`. Simulated: S2 |
| Throw away hotkeys to escape a bad record | Every hotkey starts with a handicap, and registration prices fall slowly on our subnet | Simulated: at most 2.8% of an honest miner at the three cheap places a day. Real prices unknown |
| Swap to a fresh hotkey to escape a bad record | The record follows the seat | Tested: `test_a_swapped_hotkey_keeps_its_record`, and on a local chain |
| Never open a seal once the guess looks bad | Unopened seals count as misses | Tested: `test_unrevealed_seals_are_closed_as_misses` |
| Guess yes/no answers | Finding an input that is wrong is still the work; the cap limits luck | Open: watch the hit rate on `parses` claims |
| Predict a planned feature instead of a mistake | The fix's pull request must be opened after the seal | Tested: `test_fix_whose_pull_request_was_already_open_is_not_paid`. Open: roadmaps and issues are public too |

## Miners stealing answers

| Attack | Defence | Status |
|---|---|---|
| Copy a public fix or bug report | Short window after the merge; pull request must be newer than the seal | Tested: `test_fix_pushed_before_the_seal_is_not_paid`, `test_pull_request_opened_after_the_seal_but_before_our_look_is_not_paid`. Open for bug reports filed inside the window, and for fixes pushed without naming their pull request (common in SQLGlot) |
| Copy another miner's seal | The seal includes the hotkey | Tested: `test_copied_seal_neither_blocks_the_owner_nor_opens_for_the_copier` |
| Pretend to be another miner, or repeat its request | Requests signed by hotkeys, bound to one validator, usable once | Tested: `test_real_signatures`, `test_only_registered_hotkeys_can_seal`. The local `seal` and `reveal` commands check no signature |
| Flood the validator with requests | Size, time and connection limits; three claims per change per hotkey | Partly tested: `test_too_large_is_refused_unread`. **Open** against a large attack |
| Run many hotkeys with one solver | One pot per fix, earliest seal takes it | Tested: `test_earliest_seal_takes_the_pot`. Simulated: S1. Extra hotkeys still buy extra guesses |

## Insiders

| Attack | Defence | Status |
|---|---|---|
| Send the fix upstream yourself | Maintainers still have to accept it | Open. A real fix is useful, but a trivial one could be steered |
| A maintainer plants a mistake, then fixes it | Allowlist of projects; look for miners who win on one project only | Open |

## Validators

| Attack | Defence | Status |
|---|---|---|
| Leak or steal revealed claims | Only seals are held until the window closes, so a leak cannot beat the original seal | Tested: `test_no_reveal_while_others_can_still_seal`, `test_log_does_not_give_away_open_claims` |
| Change a stored seal, time or verdict | Linked log, rebuilt and compared | Tested: `test_audit_finds_changed_history` |
| Backdate a seal by rewriting the whole log | Publish the last hash regularly; anchoring it on chain needs checking in SDK 11 | Open |
| Favour one miner | Verdicts are published and can be re-run | Checker built, publishing designed |
| Copy weights | Chain commit-reveal, chosen by the SDK when the subnet has it on | Not tried: the local chain here cannot reach the Drand service. To check on testnet |

## Hostile input

Claims are data, but the tools still parse text written by strangers.

| Risk | Defence | Status |
|---|---|---|
| Settings that load and run code | Allowlist of settings for each tool; SQLFluff's Jinja templates are off, and settings written inside the SQL are refused | Tested: `test_settings_that_could_run_code_are_refused` |
| Reaching the network | Separate network namespace; refuses to run without it | Tested: `test_no_network`, `test_refuses_to_run_without_isolation` |
| Using up memory, time or disk | Hard limits, whole process tree killed | Memory and time tested. File size limit set, not tested |
| Faking the result by printing it | The result has its own channel | Tested: `test_printing_cannot_replace_the_result` |
| Reading secrets from the environment | Empty environment | Tested: `test_secrets_in_the_environment_are_not_passed_on` |
| **Reading files on the machine** | None yet. A container is planned | **Open.** Keep the coldkey off this machine. The validator's hotkey is on it, so a hostile tool version could read it until the container exists. The task store is readable too, though a tool has no network to send it anywhere |

Installing a tool's dependencies also runs other people's code. That is done by hand, for allowed tools only, with the tool version
pinned. Indirect dependencies are not pinned yet.
