---
name: detect-failed-jobs
description: Work out each scheduled job's final status from the scheduler's merged event log and list the jobs that need attention.
---

# Which jobs need attention

The person names the jobs that should have run and attaches the scheduler logs. Read all the attached pieces of the log together. The scheduler merges lines from several workers, so neither file order nor line order tells you what happened last.

An event line has the form `<timestamp> seq=<n> job=<job id> <EVENT>`. The timestamp is UTC to the second in `YYYY-MM-DDTHH:MM:SSZ` format. The scheduler gives each event its own numeric sequence number. The event is one of `QUEUED`, `START`, `ERROR` or `SUCCESS`. Worker notes and heartbeats carry no event.

## Final status

- For each job the person names, take all its events and order them by timestamp; two events with the same timestamp are ordered by `seq`, the larger one later. Never use the order the lines appear in the file.
- The latest event decides the status: `QUEUED` is `queued`, `START` is `running`, `ERROR` is `failed`, `SUCCESS` is `succeeded`.
- A job with no events at all is `missing`.

## Needs attention

A job needs attention when its final status is `failed`, `running` (it started and never finished) or `missing` (it never ran). A job still `queued` or `succeeded` does not.

## Output format

You can briefly explain what happened before the answer. Start the answer with `<answer>` on its own line. Write one `<job id>: <status>` line per job, in the order the person named them. Then write `Needs attention:` followed by a space and the jobs in that same order, separated by `, `. Write `Needs attention: none` if the list is empty. Close with `</answer>` on its own line.

```
<answer>
etl-orders: succeeded
etl-customers: failed
export-finance: queued
Needs attention: etl-customers
</answer>
```
