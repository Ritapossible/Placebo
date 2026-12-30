# Live claims

Sealed claims about changes that had just been merged. Each file lists the seals of one day: hashes that commit us to an exact
input and expected output without showing them. The date of the commit that added a file shows the seals existed by then.

| Field | Meaning |
|---|---|
| `task` | Tool and merged commit the claim is about |
| `seal` | Hash of the claim, the hotkey and a secret salt (`seal()` in `placebo/checker/claim.py`) |
| `time` | When our store received it, in Unix seconds |
| `head`, `max_pr` | The project's newest commit and highest pull request number seen right after. A fix must be newer than both |
| `log_head` | Last hash of our store's log at that moment |

All of these come from our own solver, an AI coding agent, under the hotkey name `house-solver`. It is a label, not a registered
key. The solver read the merged changes and tried inputs. It did not look at open issues or pull requests. We expect many claims
to be wrong or never settled. Claims and salts are published when they settle or expire.
