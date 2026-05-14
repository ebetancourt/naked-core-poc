# Naked Robotic Core — POC

Minimal demonstration of the "naked robotic core + rig contract" architecture.

## What this is

A small CLI that demonstrates the bidirectional rig ↔ core contract:

- **Rig → Core**: markdown files in `rig_inputs/` describe the spec, verifier,
  context, research, and interest items.
- **Core**: a `deepagents` agent that runs plan → act → verify → iterate on the
  `demo_project/`, using the verifier hook to gate completion.
- **Core → Rig**: outputs in `outputs/` — the verified artifact, a provenance
  trace of what happened, and a structured lessons_learned document addressing
  the rig's interest items plus unknown unknowns.

## Setup

```bash
uv sync                                  # install deps
export ANTHROPIC_API_KEY=...             # required
chmod +x rig_inputs/verifier.sh
```

## Run

```bash
uv run python core.py
```

You'll see the core load the rig inputs, then run the agent loop. The agent
will inspect the demo project, identify the bug in `converter.py`, fix it,
verify all tests pass, then produce its lessons_learned document.

## Outputs

After a successful run, `outputs/` will contain:

- `artifact/converter.py` — the fixed code
- `artifact/test_converter.py` — unchanged tests
- `provenance_trace.md` — full message-by-message trace of the core's loop
- `lessons_learned.md` — structured findings on each interest item + unknown unknowns

## Resetting

To re-run from a clean state, restore the bug in `demo_project/converter.py`:

```python
# In celsius_to_fahrenheit:
return c * 9 / 5 - 32  # bug
```

Then `uv run python core.py` again.
