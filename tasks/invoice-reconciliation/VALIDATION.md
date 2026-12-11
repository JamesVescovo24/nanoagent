# Invoice reconciliation pilot validation

The December 11, 2026 pilot passed **10 of 10 cases (100%)**. It used **38 tool calls**, for an average of **3.8 per case**. This is **Medium** under the course rule that an average above 2 and at most 4 counts as Medium. [Final project announcement](../../announcement/final-project.md)

## Evaluation settings

- Benchmark **0.6.2** and task code hash `03537408`.
- Reference harness **Codex 0.167.0**, using the provided harness on Linux under WSL2.
- Model `deepseek/deepseek-v4.1-flash-1017` via OpenRouter, pinned to `nebius` with provider fallback disabled. All 40 saved model requests used `medium` reasoning effort and a 943,718-token output limit.
- The checkout configures a 1,048,576-token context window, a 900-second run timeout, and up to eight concurrent runs. The pilot has one run for each case `001` through `010`. [Run settings](../../benchmark/config.yaml) · [Sweep defaults](../../benchmark/sweep.yaml)

## Recorded results

| Case | Tool calls | Verifier result |
| --- | ---: | --- |
| 001 | 4 | Pass |
| 002 | 4 | Pass |
| 003 | 4 | Pass |
| 004 | 4 | Pass |
| 005 | 3 | Pass |
| 006 | 5 | Pass |
| 007 | 4 | Pass |
| 008 | 4 | Pass |
| 009 | 3 | Pass |
| 010 | 3 | Pass |
| **Total** | **38** | **10 of 10 passed** |

There were no failures. Every saved run recorded `result.check.correct` as `true` and `result.error` as `null`. Each `efficiency.tool_calls` value matched the count of `assistant_tool_call` entries in its `transcript.json`. Each final answer block also matched that run's recorded expected balances.

## Reproduction

From the project root, use benchmark `0.6.2` and the evaluated task snapshot to collect a comparable pilot and view its results.

```bash
./run.sh sweep 'tasks=[invoice-reconciliation]' 'harnesses=[codex]' 'models=[deepseek/deepseek-v4.1-flash-1017]' repeats=1 max_parallel=8
./run.sh view
```

The existing evidence is in `outputs/task-invoice-reconciliation--task-code-hash-03537408--benchmark-version-0.6.2--*/result.json`, with matching transcripts and request logs in each run folder. Use the recorded hash to find these results after Git starts tracking this report, since the benchmark includes tracked task files in its hash.
