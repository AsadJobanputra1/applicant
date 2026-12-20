# Run trace

Every tailoring or application run writes a step log to `JOB/trace.jsonl`, so the dashboard (`/applicant:dashboard`, Runs tab) can show what happened: which agent ran on which model, how long each step took, what it read and wrote, which questions were asked, and what failed.

The skill that coordinates the run writes the trace, not the agents. Write an event before and after each agent call and script, using:

```bash
SCRIPTS/trace.py JOB --run <run> --step <step> --status <start|done|error|info> \
  [--agent NAME] [--model MODEL] [--inputs a,b] [--outputs c,d] [--note "short text"] [--data '<json object>']
```

- `run`: `tailor`, `apply`, `score` or `cover-letter`.
- `step`: the agent name (`posting-reader`, `tailor`, `jobeasy-runner`, `scorer`, `form-filler`, `account-creator`, `account-verifier`) or the stage (`compare`, `questions`, `render`, `submit`).
- `start` carries `--agent` and `--model`; the matching `done` or `error` closes it and the dashboard shows the time between them. A `start` with no close shows as "never finished", which is usually where a run died.
- `error`: put the cause in `--note` (the tool error, `unavailable`, `needs_paste`, a script's exit message).
- `info`: something worth seeing that is not a step, such as a question round.
- Paths in `--inputs` and `--outputs` are relative to `JOB`.
- The trace is a debugging aid. If `trace.py` fails, say so once and carry on with the run.

## Events each run writes

### Tailoring (`--run tailor`)
| When | Event |
|---|---|
| Each agent call | `start` with agent and model, then `done` with its output files, or `error` with the reason |
| `compare_candidates.py` | `--step compare --status done --note "winner <name>, keyword <x>%"` |
| Each question round | `--step questions --status info --data '{"round": n, "asked": [...], "answers_saved": [...]}'` |
| Render | `--step render --status done --outputs "<docx name>"` |

### Applying (`--run apply`)
| When | Event |
|---|---|
| Account agents | `start` then `done` or `error`, with the result (`created`, `needs_verification`, `blocked`) in `--note` |
| Each form page | `--step form-page --status info --data` with the form-filler's return: `{"page": n, "title": "...", "fields": [{"label", "value", "source"}], "skipped": [labels left for the user], "errors": [...]}` |
| Each answer the user gave for a page | in the same page event's `fields`, with `"source": "user, this run"` |
| Submit | `--step submit --status done --note "<confirmation text>"` or `error` |

Keep personal values short in `--data`: labels and the values typed, not documents. Never put passwords or verification codes in the trace.
