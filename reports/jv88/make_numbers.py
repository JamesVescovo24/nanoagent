"""The report's numbers, Task 0 tables and main figure, from the current runs in outputs/.

    uv run --with matplotlib reports/<NetID>/make_numbers.py

It reads report.yaml beside it (overrides as key=value after the script) and writes, beside it, numbers.tex (a macro for
every number the report states), task0.tex (one table per task), comparison.tex and main_plot.pdf. Task 0 requires
exactly one run per case, harness and model through task0_last_start. The comparison requires exactly
comparison_repeats runs per case and arm on the same model. Both require the current task code, benchmark version
and harness version. A run that ended in an error is a failure, with its error as the reason.
"""

import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from statistics import mean, stdev

import matplotlib.pyplot as plt
from omegaconf import MISSING
from slimconfig import Config, load_config

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "benchmark"))

import plugins  # noqa: E402
from run import harness_version, run_prefix  # noqa: E402

DIGITS = "Zero One Two Three Four Five Six Seven Eight Nine".split()
LIST_COMMAND = re.compile(r"(?:^|[;&|\n])\s*(?:(?:ls|find)(?=\s|$)|rg[ \t]+--files(?=\s|$))")
TEX_CHARACTERS = str.maketrans({
    **{char: "\\" + char for char in "&%$#_{}"},
    "\\": r"\textbackslash{}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
    "<": r"\textless{}", ">": r"\textgreater{}", "|": r"\textbar{}",
})


@dataclass
class ReportConfig(Config):
    tasks: list[str] = MISSING
    models: list[str] = MISSING
    harnesses: list[str] = MISSING
    task0_last_start: str | None = None
    comparison_model: str = MISSING
    comparison_harnesses: list[str] = MISSING
    comparison_repeats: int = MISSING


def macro(*parts: str) -> str:
    """A LaTeX macro name from names such as a harness's and a model's: letters only, digits spelled out."""
    words = re.split(r"[^A-Za-z]+", re.sub(r"\d", lambda d: f" {DIGITS[int(d.group())]} ", " ".join(parts)))
    return "".join(word[:1].upper() + word[1:] for word in words)


def tex(text: str) -> str:
    return text.translate(TEX_CHARACTERS)


def reason_tex(text: str) -> str:
    """Render errors safely in pdfLaTeX and allow line breaks in long tokens."""
    visible = re.sub(r"[^\x20-\x7e\t\r\n]", lambda char: rf"\u{{{ord(char[0]):04X}}}", text)
    return "\\par\n".join(
        r"\allowbreak{}".join(tex(part) for part in re.findall(r"\s+|\S{1,24}", line))
        for line in visible.splitlines()
    )


def short(model: str) -> str:
    return model.split("/")[-1]


def runs(config: ReportConfig, *, comparison: bool = False) -> dict[tuple[str, str, str], list[dict]]:
    """Select either the frozen Task 0 or the complete repeated comparison."""
    if comparison:
        harnesses = config.comparison_harnesses
        if len(harnesses) != 2 or harnesses[0] == harnesses[1]:
            raise SystemExit("comparison_harnesses must name a baseline and a distinct variant")
        models = [config.comparison_model]
        repeats = config.comparison_repeats
        if repeats < 3:
            raise SystemExit("comparison_repeats must be at least three")
        label, last_start = "Comparison", None
    else:
        harnesses, models, repeats = config.harnesses, config.models, 1
        label, last_start = "Task 0", config.task0_last_start
    version = plugins.benchmark_version()
    hashes = {task: plugins.task_code_hash(task) for task in config.tasks}
    harness_versions = {harness: harness_version(harness) for harness in harnesses}
    found: dict[tuple[str, str, str, str], list[dict]] = {}
    for path in sorted((ROOT / "outputs").glob("*/result.json")):
        result = json.loads(path.read_text(encoding="utf-8"))
        run = result["run"]
        if (
            run["benchmark_version"] == version
            and hashes.get(run["task"]) == run["task_code_hash"]
            and harness_versions.get(run["harness"]) == run["harness_version"]
            and run["model"] in models
            and (last_start is None or run["started_at"] <= last_start)
        ):
            found.setdefault((run["task"], run["case"], run["harness"], run["model"]), []).append(result)
    grouped: dict[tuple[str, str, str], list[dict]] = {}
    for task in config.tasks:
        for harness in harnesses:
            for model in models:
                grouped[task, harness, model] = []
                for case in plugins.use_cases(task):
                    made = found.get((task, case.id, harness, model), [])
                    if len(made) != repeats:
                        through = f" through {last_start}" if last_start is not None else ""
                        raise SystemExit(
                            f"{label} needs exactly {repeats} current run(s) of {task} case {case.id} on {harness} and {model}"
                            f"{through}, found {len(made)}."
                        )
                    grouped[task, harness, model] += made
    return grouped


def right(result: dict) -> bool:
    return result["result"]["error"] is None and result["result"]["check"]["correct"]


def why(result: dict) -> str:
    return result["result"]["error"] if result["result"]["error"] is not None else result["result"]["check"]["reason"]


def stats(results: list[dict]) -> dict[str, float]:
    """Counts, mean resource use per run, and total cost."""
    tokens = [r["efficiency"]["tokens"] for r in results]
    return {
        "runs": len(results),
        "right": sum(map(right, results)),
        "harness_errors": sum(r["result"]["error"] is not None for r in results),
        "cached": mean(t["cached_input"] for t in tokens),
        "input": mean(t["input"] for t in tokens),
        "output": mean(t["output"] for t in tokens),
        "seconds": mean(r["efficiency"]["seconds"]["total"] for r in results),
        "model_calls": mean(r["efficiency"]["model_calls"] for r in results),
        "tool_calls": mean(r["efficiency"]["tool_calls"] for r in results),
        "cost": sum(r["efficiency"]["cost_usd"] for r in results),
    }


def numbers(config: ReportConfig, grouped: dict[tuple[str, str, str], list[dict]]) -> str:
    """For each harness and model over all the tasks, e.g. \\CodexDeepseekVFourOneFlashOneZeroOneSevenAccuracy, its
    stats; then \\TotalRuns and \\TotalCost of every run counted."""
    lines = []
    for harness in config.harnesses:
        for model in config.models:
            s = stats([r for task in config.tasks for r in grouped[task, harness, model]])
            values = {"Runs": s["runs"], "Right": s["right"], "Accuracy": f"{100 * s['right'] / s['runs']:.0f}", "Input": f"{s['input']:,.0f}",
                      "Output": f"{s['output']:,.0f}", "Seconds": f"{s['seconds']:.1f}", "Cost": f"{s['cost']:.2f}"}
            lines += [f"\\newcommand{{\\{macro(harness, short(model))}{key}}}{{{value}}}" for key, value in values.items()]
    every = [r for made in grouped.values() for r in made]
    lines += [f"\\newcommand{{\\TotalRuns}}{{{len(every)}}}", f"\\newcommand{{\\TotalCost}}{{{sum(r['efficiency']['cost_usd'] for r in every):.2f}}}"]
    return "\n".join(lines) + "\n"


def task0(config: ReportConfig, grouped: dict[tuple[str, str, str], list[dict]]) -> str:
    """One table per task: a row per model and harness with the mean of each measurement over its runs and the runs right,
    then every failed run with the verifier's reason or the harness's error."""
    parts = []
    for task in config.tasks:
        rows, task_runs = [], []
        for model in config.models:
            for harness in config.harnesses:
                made = grouped[task, harness, model]
                s = stats(made)
                rows.append(f"{tex(short(model))} & {tex(harness)} & {s['cached']:,.0f} & {s['input']:,.0f} & {s['output']:,.0f} & {s['right']}/{s['runs']} & {s['seconds']:.1f} \\\\")
                task_runs.extend(made)
        parts += [
            f"\\paragraph{{{tex(task)}.}}",
            "\\begin{center}\\small",
            "\\begin{tabular}{llrrrcr}\\toprule",
            "Model & Harness & Cached & Input (incl.\\ cached) & Output & Right & Latency (s) \\\\\\midrule",
            *rows,
            "\\bottomrule\\end{tabular}\\end{center}",
            *failures(task_runs),
        ]
    return "\n".join(parts)


def failures(results: list[dict], *, include_task: bool = False) -> list[str]:
    items = []
    for result in results:
        if right(result):
            continue
        run = result["run"]
        location = f"{short(run['model'])}, {run['harness']}, case {run['case']} ({run['started_at']})"
        if include_task:
            location = f"{run['task']}, {location}"
        source = "Harness error" if result["result"]["error"] is not None else "Verifier"
        items.append(f"\\item {tex(location)}\\par\n{source}. {reason_tex(why(result))}")
    if not items:
        return ["\\noindent No failed runs.\n"]
    return ["\\noindent Failed runs", "\\begin{itemize}\\small\\raggedright", *items, "\\end{itemize}\n"]


def comparison_stats(results: list[dict]) -> tuple[dict[str, float], dict[tuple[str, str], dict[str, float]]]:
    by_case = {}
    for result in results:
        run = result["run"]
        by_case.setdefault((run["task"], run["case"]), []).append(result)
    summary = stats(results)
    summary["model_calls_sd"] = mean(stdev(r["efficiency"]["model_calls"] for r in made) for made in by_case.values())
    summary["input_sd"] = mean(stdev(r["efficiency"]["tokens"]["input"] for r in made) for made in by_case.values())
    return summary, {case: stats(made) for case, made in by_case.items()}


def inspection(result: dict) -> str | None:
    """Classify the first observed skill read and attachment listing by model turn.

    Require the full skill in a successful result and a recognized Codex listing command with a supplied
    filename in its output. This misses excerpts, unrecognized listing commands and inspections inside scripts.
    A missing observation does not establish that either action was skipped.
    """
    run = result["run"]
    prefix = run_prefix(run["task"], run["task_code_hash"], run["benchmark_version"], run["case"], run["harness"], run["model"])
    path = ROOT / "outputs" / f"{prefix}--started-at-{run['started_at']}" / "transcript.json"
    entries = json.loads(path.read_text(encoding="utf-8"))["entries"]
    calls = {entry["tool_call_id"]: entry for entry in entries if entry["type"] == "assistant_tool_call"}
    skill = result["given"]["skill"]["text"].strip()
    names = [re.compile(rf"(?<![\w.-]){re.escape(Path(name).name)}(?![\w.-])") for name in result["workspace"]["given"]]
    skill_reads, listings = {}, {}
    for entry in entries:
        if entry["type"] != "tool_result" or entry["is_error"]:
            continue
        call_id = entry["tool_call_id"]
        call = calls[call_id]
        output = entry["content"]
        if skill in output:
            skill_reads[call_id] = call["model_call"]
        tool = call["content"]
        args = tool["arguments"]
        if tool["name"] == "exec_command" and isinstance(args, dict) and LIST_COMMAND.search(args.get("cmd", "")):
            listing_output = output.replace(skill, "")
            if any(name.search(listing_output) for name in names):
                listings[call_id] = call["model_call"]
    if not skill_reads or not listings:
        return None
    first_skill, first_listing = min(skill_reads.values()), min(listings.values())
    if first_skill != first_listing:
        return "separate turns"
    if any(skill_reads[call_id] == first_skill for call_id in skill_reads.keys() & listings.keys()):
        return "same call"
    return "same turn"


def comparison_report(config: ReportConfig, grouped: dict[tuple[str, str, str], list[dict]]) -> tuple[str, str]:
    """Generate macros and a table with repeat statistics and matched-case differences."""
    model = config.comparison_model
    rows, macros = [], []
    scopes = [(task, [task]) for task in config.tasks]
    scopes.append(("overall", config.tasks))
    for label, tasks in scopes:
        prefix = macro("comparison", label)
        case_summaries = []
        for arm, harness in zip(("Baseline", "Variant"), config.comparison_harnesses, strict=True):
            results = [r for task in tasks for r in grouped[task, harness, model]]
            s, cases = comparison_stats(results)
            case_summaries.append(cases)
            values = {
                "Runs": s["runs"], "Right": s["right"], "Failed": s["runs"] - s["right"], "HarnessErrors": s["harness_errors"],
                "Accuracy": f"{100 * s['right'] / s['runs']:.1f}", "ModelCalls": f"{s['model_calls']:.2f}",
                "Input": f"{s['input']:,.0f}", "ModelCallsSD": f"{s['model_calls_sd']:.2f}", "InputSD": f"{s['input_sd']:,.0f}",
                "Seconds": f"{s['seconds']:.1f}", "ToolCalls": f"{s['tool_calls']:.2f}", "Output": f"{s['output']:,.0f}",
                "Cached": f"{s['cached']:,.0f}", "Cost": f"{s['cost']:.4f}",
            }
            if label == "overall":
                # Keep every selected run, including errors, in the Runs denominator.
                observations = [inspection(result) for result in results]
                same_call = observations.count("same call")
                values.update({
                    "InspectionSameCall": same_call,
                    "InspectionSameTurn": same_call + observations.count("same turn"),
                    "InspectionSeparateTurns": observations.count("separate turns"),
                    "InspectionBoth": len(observations) - observations.count(None),
                })
            macros.extend(f"\\newcommand{{\\{prefix}{arm}{key}}}{{{value}}}" for key, value in values.items())
            cells = [tex(label), arm, f"{values['Right']}/{values['Runs']}"]
            cells.extend(values[key] for key in ("ModelCalls", "Input", "ModelCallsSD", "InputSD"))
            rows.append(" & ".join(cells) + r" \\")

        baseline, variant = case_summaries
        success = [100 * (variant[case]["right"] - s["right"]) / s["runs"] for case, s in baseline.items()]
        calls = [variant[case]["model_calls"] - s["model_calls"] for case, s in baseline.items()]
        tokens = [variant[case]["input"] - s["input"] for case, s in baseline.items()]
        paired = {
            "Cases": len(baseline),
            "SuccessDelta": f"{mean(success):+.1f}", "ModelCallsDelta": f"{mean(calls):+.2f}", "InputDelta": f"{mean(tokens):+,.0f}",
            "HigherSuccessCases": sum(delta > 0 for delta in success), "LowerSuccessCases": sum(delta < 0 for delta in success),
            "FewerModelCallsCases": sum(delta < 0 for delta in calls), "FewerInputCases": sum(delta < 0 for delta in tokens),
        }
        macros.extend(f"\\newcommand{{\\{prefix}{key}}}{{{value}}}" for key, value in paired.items())

    table = [
        "\\begin{center}\\small",
        "\\begin{tabular}{llrrrrr}\\toprule",
        "Task & Arm & Right & Model calls & Input & Call SD & Input SD \\\\\\midrule",
        *rows,
        "\\bottomrule\\end{tabular}\\end{center}",
        *failures([r for made in grouped.values() for r in made], include_task=True),
    ]
    macros.append(f"\\newcommand{{\\ComparisonRepeats}}{{{config.comparison_repeats}}}")
    return "\n".join(macros) + "\n", "\n".join(table).rstrip("\n") + "\n"


def figure(config: ReportConfig, grouped: dict[tuple[str, str, str], list[dict]]) -> None:
    """Success, model calls, and input tokens of each comparison arm by task."""
    model = config.comparison_model
    harnesses = config.comparison_harnesses
    fig, (top, middle, bottom) = plt.subplots(3, 1, figsize=(7, 6.6), sharex=True)
    width = 0.8 / len(harnesses)
    for i, harness in enumerate(harnesses):
        xs = [t + (i - (len(harnesses) - 1) / 2) * width for t in range(len(config.tasks))]
        s = [stats(grouped[task, harness, model]) for task in config.tasks]
        top.bar(xs, [100 * x["right"] / x["runs"] for x in s], width, label=harness)
        middle.bar(xs, [x["model_calls"] for x in s], width)
        bottom.bar(xs, [x["input"] for x in s], width)
    top.set_ylabel("Runs right (%)")
    middle.set_ylabel("Model calls per run")
    bottom.set_ylabel("Input tokens per run")
    bottom.set_xticks(range(len(config.tasks)), config.tasks, rotation=25, ha="right", fontsize=8)
    top.legend(fontsize=8, ncol=len(harnesses))
    top.set_title(model, fontsize=9)
    fig.tight_layout()
    fig.savefig(HERE / "main_plot.pdf")


def main(config: ReportConfig) -> None:
    grouped = runs(config)
    repeated = runs(config, comparison=True)
    comparison_macros, comparison_table = comparison_report(config, repeated)
    (HERE / "numbers.tex").write_text(numbers(config, grouped) + comparison_macros, encoding="utf-8")
    (HERE / "task0.tex").write_text(task0(config, grouped), encoding="utf-8")
    (HERE / "comparison.tex").write_text(comparison_table, encoding="utf-8")
    figure(config, repeated)
    print(f"wrote numbers.tex, task0.tex, comparison.tex and main_plot.pdf in {HERE}")


if __name__ == "__main__":
    main(load_config(ReportConfig, [str(HERE / "report.yaml"), *sys.argv[1:]]))
