"""Naked Robotic Core — POC.

Demonstrates the rig ↔ core contract by:
1. Loading markdown inputs from rig_inputs/
2. Constructing a deepagents agent with the verifier as a tool
3. Running plan → act → verify → iterate
4. Writing outputs to outputs/
"""
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from deepagents import create_deep_agent
from deepagents.backends import LocalShellBackend
from langchain_anthropic import ChatAnthropic

ROOT = Path(__file__).parent
RIG_INPUTS = ROOT / "rig_inputs"
DEMO_PROJECT = ROOT / "demo_project"
OUTPUTS = ROOT / "outputs"

MODEL = "claude-haiku-4-5-20251001"
MAX_VERIFY_ATTEMPTS = 5

verify_call_count = 0


def load_rig_inputs() -> dict:
    """Read the markdown files the rig sends down to the core."""
    return {
        "spec": (RIG_INPUTS / "spec.md").read_text(),
        "context": (RIG_INPUTS / "context.md").read_text(),
        "research": (RIG_INPUTS / "research.md").read_text(),
        "interest_items": (RIG_INPUTS / "interest_items.md").read_text(),
    }


def verify() -> str:
    """The verifier hook the rig declares into the core.

    Runs the verifier shell script and returns a structured pass/fail result
    that the agent can act on.
    """
    global verify_call_count
    verify_call_count += 1
    print(f"\n  [verify call #{verify_call_count}]")
    if verify_call_count > MAX_VERIFY_ATTEMPTS:
        raise RuntimeError(
            f"Verify attempt limit reached ({MAX_VERIFY_ATTEMPTS}). "
            "Escalating to rig — core could not find a passing solution."
        )

    result = subprocess.run(
        ["bash", str(RIG_INPUTS / "verifier.sh")],
        capture_output=True,
        text=True,
        cwd=ROOT,
    )
    if result.returncode == 0:
        output = f"PASS\n\n{result.stdout}"
        print(f"  [verify result] PASS")
    else:
        output = (
            f"FAIL (exit code {result.returncode})\n\n"
            f"STDOUT:\n{result.stdout}\n\n"
            f"STDERR:\n{result.stderr}"
        )
        print(f"  [verify result] FAIL")
        if result.stdout.strip():
            print(result.stdout.rstrip())
        if result.stderr.strip():
            print(result.stderr.rstrip())
    return output


def build_system_prompt(inputs: dict) -> str:
    """Assemble the rig's inputs into the core's operating prompt."""
    return f"""You are the Naked Robotic Core — a domain-agnostic agentic engineering loop.

Your loop is: plan → act → verify → iterate, with bounded self-correction.
Use the `verify` tool after substantive changes. If it returns FAIL, use the error
trace to self-correct and try again. Maximum 5 verification attempts. When verify
returns PASS, you are done — stop.

The rig has provided you the following inbound contract:

## SPEC (what you are being asked to do)

{inputs['spec']}

## CONTEXT (rig's curated long-term memory, scoped to this task)

{inputs['context']}

## RESEARCH (domain research the rig completed before invoking you)

{inputs['research']}

## INTEREST ITEMS (known unknowns the rig wants you to investigate during your work)

{inputs['interest_items']}

## Tools available to you
- File operations (read_file, write_file, edit_file): for inspecting and modifying code
- Shell: for running commands as needed
- `verify`: the verifier hook. Call this after meaningful changes. Returns PASS or FAIL with error trace.

## Working directory
All files use absolute paths starting with `/`. The demo project is at:
  `/demo_project/converter.py`     ← contains the bug, edit this
  `/demo_project/test_converter.py` ← do NOT modify this

## Operating principles
- State your plan briefly before executing
- After each action, say what you did and why
- Be methodical; do not skip the verify step
- Track observations as you work — you will be asked to surface findings on the
  interest items AND any unknown unknowns at the end
"""


def run_core() -> dict:
    """Invoke the core. Returns the final agent state."""
    print("\n" + "=" * 60)
    print("  NAKED ROBOTIC CORE — POC")
    print("=" * 60)

    print("\n[1] Loading rig inputs (rig → core)...")
    inputs = load_rig_inputs()
    for k in inputs:
        print(f"    - {k}.md  ({len(inputs[k])} chars)")

    print(f"\n[2] Constructing core agent (model: {MODEL})...")
    print("    - Verifier hook registered as tool")
    print("    - Built-in tools available: file ops, shell")

    model = ChatAnthropic(model=MODEL, max_tokens=8192)
    agent = create_deep_agent(
        model=model,
        tools=[verify],
        system_prompt=build_system_prompt(inputs),
        backend=LocalShellBackend(root_dir=str(ROOT)),
    )

    print("\n[3] Invoking core loop. Plan → Act → Verify → Iterate...\n")
    print("-" * 60)
    result = agent.invoke({
        "messages": [{"role": "user", "content": inputs["spec"]}]
    })
    print("-" * 60)

    print(f"\n[4] Core run complete. Verify calls: {verify_call_count}. Generating outbound contract...")

    OUTPUTS.mkdir(exist_ok=True)
    (OUTPUTS / "artifact").mkdir(exist_ok=True)

    write_artifact()
    write_provenance(result)
    write_lessons(agent, inputs, result)

    print(f"\n[5] Outbound artifacts written to {OUTPUTS}/")
    print("    - artifact/         (verified output)")
    print("    - provenance_trace.md")
    print("    - lessons_learned.md")
    print()


def write_artifact() -> None:
    """Copy the (modified) demo_project files to outputs/artifact/."""
    for src in DEMO_PROJECT.iterdir():
        if src.is_file():
            shutil.copy(src, OUTPUTS / "artifact" / src.name)


def write_provenance(result: dict) -> None:
    """Capture the agent's full message trace as provenance."""
    lines = ["# Provenance Trace", ""]
    lines.append(f"_Generated: {datetime.now(timezone.utc).isoformat()}_")
    lines.append("")
    lines.append("Full message log from the core's run. Demonstrates the")
    lines.append("plan → act → verify → iterate loop.")
    lines.append("")
    lines.append("---")
    lines.append("")

    for i, msg in enumerate(result.get("messages", [])):
        role = getattr(msg, "type", None) or (msg.get("role") if isinstance(msg, dict) else "?")
        content = getattr(msg, "content", None) or (msg.get("content") if isinstance(msg, dict) else str(msg))
        if isinstance(content, list):
            content = "\n".join(str(c) for c in content)
        lines.append(f"## Step {i + 1} — {role}")
        lines.append("")
        lines.append("```")
        lines.append(str(content)[:4000])
        lines.append("```")
        lines.append("")

    (OUTPUTS / "provenance_trace.md").write_text("\n".join(lines))


def write_lessons(agent, inputs: dict, prior_result: dict) -> None:
    """Second invocation: ask the core to produce structured lessons_learned."""
    request = f"""Now produce a `lessons_learned.md` document as your outbound contract back to the rig.

## Structure required

```markdown
# Lessons Learned

## Addressed interest items
(For each numbered interest item the rig sent you, write a finding based on what
you observed during the task. Be specific. If you didn't have evidence to answer
an item, say so explicitly.)

### 1. [restate the interest item]
[your finding]

### 2. [restate the interest item]
[your finding]

### 3. [restate the interest item]
[your finding]

## Unknown unknowns
(Reserved channel: observations you made during the task that the rig DID NOT
ask about, but which seem worth recording. Could be: code quality issues,
convention violations, security concerns, missing tests, anything you noticed
that would be useful for the rig's long-term memory curation. Each item should
be 1-2 sentences.)

- [observation 1]
- [observation 2]
- ...
```

## The interest items you were asked about

{inputs['interest_items']}

Respond ONLY with the markdown content of `lessons_learned.md` — no preamble,
no explanation, no code fences around the whole thing. Just the document.
"""

    result = agent.invoke({
        "messages": prior_result["messages"] + [
            {"role": "user", "content": request}
        ]
    })

    last_msg = result["messages"][-1]
    content = getattr(last_msg, "content", None) or last_msg.get("content", "")
    if isinstance(content, list):
        content = "\n".join(str(c) for c in content)

    (OUTPUTS / "lessons_learned.md").write_text(str(content))


if __name__ == "__main__":
    try:
        run_core()
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        sys.exit(130)
