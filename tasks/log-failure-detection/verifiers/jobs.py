"""What every log-failure-detection verifier shares: the jobs the prompt names and the case's attached logs read
into the student's jobs and events, the student's replay (verifier/rules.py, copied below with its KINDS and FAIL) for each job's final
status, and the reply's lines checked."""

import json
import re
from dataclasses import dataclass
from pathlib import Path

TASK = Path(__file__).resolve().parent.parent
KINDS = {'QUEUED': 'queued', 'START': 'running', 'ERROR': 'failed', 'SUCCESS': 'succeeded'}
FAIL = {'running', 'failed', 'missing'}


@dataclass
class Event:
    job_id: str
    timestamp: str
    sequence: int
    event: str


def replay(jobs, events):
    if len(set(jobs)) != len(jobs) or any(not isinstance(job, str) or not job for job in jobs):
        return None
    sequence = set()
    grouped = {job: [] for job in jobs}
    for e in events:
        if e.job_id not in grouped or e.event not in KINDS or type(e.sequence) is not int or e.sequence in sequence:
            return None
        if not isinstance(e.timestamp, str) or len(e.timestamp) != 20 or not e.timestamp.endswith('Z'):
            return None
        sequence.add(e.sequence)
        grouped[e.job_id].append(e)
    return {job: (KINDS[sorted(grouped[job], key=lambda e: (e.timestamp, e.sequence))[-1].event] if grouped[job] else 'missing') for job in jobs}


def read(case):
    """Read event records from every attached log in the case."""
    source = json.loads((TASK / "use-cases" / f"{case}.json").read_text(encoding="utf-8"))
    event_line = re.compile(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z) seq=(\d+) job=(\S+) (QUEUED|START|ERROR|SUCCESS)")
    events = []
    for stored in source["files"].values():
        for line in (TASK / stored).read_text(encoding="utf-8").splitlines():
            if found := event_line.fullmatch(line.strip()):
                stamp, seq, job, kind = found.groups()
                events.append(Event(job, stamp, int(seq), kind))
    return events


def answer(case, jobs):
    """The answer lines for the jobs the prompt names, in its order. The log also holds other jobs' events, which
    the student's replay is not given."""
    events = [e for e in read(case) if e.job_id in jobs]
    statuses = replay(jobs, events)
    if statuses is None:
        raise ValueError(f"case {case}: the student's replay rejects the log")
    attention = [job for job in jobs if statuses[job] in FAIL]
    return [f"{job}: {statuses[job]}" for job in jobs] + [f"Needs attention: {', '.join(attention) or 'none'}"]


def check_answer(run, expected):
    entries = json.loads((Path(run) / "transcript.json").read_text(encoding="utf-8"))["entries"]
    replies = [entry["content"] for entry in entries if entry["type"] == "assistant_message"]
    reply = replies[-1] if replies else ""
    found = list(re.finditer(r"<answer>(.*?)</answer>", reply, re.S))
    if not found:
        return {"correct": False, "reason": "the final reply has no <answer> ... </answer> block"}
    last = found[-1]
    for tag, start, end in (("<answer>", last.start(), last.start(1)), ("</answer>", last.end(1), last.end())):
        before = reply[:start].rsplit("\n", 1)[-1]
        after = reply[end:].split("\n", 1)[0]
        if before.strip() or after.strip():
            return {"correct": False, "reason": f"{tag} must be on its own line"}
    got = [line.strip() for line in last.group(1).splitlines() if line.strip()]
    for index, want in enumerate(expected):
        if index >= len(got):
            return {"correct": False, "reason": f"the answer stops before {want!r}"}
        if got[index] != want:
            return {"correct": False, "reason": f"the answer has {got[index]!r} where {want!r} belongs"}
    if len(got) > len(expected):
        return {"correct": False, "reason": f"the answer has extra lines: {got[len(expected):]}"}
    return {"correct": True, "reason": f"the answer's {len(expected)} lines are right"}
