"""
Turn experiments/results/results.json into a readable Markdown file,
experiments/results/results.md, with every case's plan, timings, counters and
EXPLAIN ANALYZE output. (The JSON is the raw record; this is for reading.)

Run:  python experiments/export_results_md.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
JSON_PATH = os.path.join(HERE, "results", "results.json")
MD_PATH = os.path.join(HERE, "results", "results.md")


def ms(seconds):
    # Format a time in seconds as milliseconds, or "timed out" when missing
    if seconds is None:
        return "timed out"
    return f"{seconds * 1000:,.1f} ms"


def main():
    with open(JSON_PATH) as f:
        results = json.load(f)

    lines = ["# Experiment results (generated from results.json)", ""]
    for key in sorted(results, key=lambda_free_sort_key):
        experiment = results[key]
        lines.append(f"## {key}: {experiment.get('title', '')}")
        lines.append("")
        if "results" not in experiment:
            # E12 / E13 store other shapes; print them as JSON
            lines.append("```json")
            lines.append(json.dumps(experiment, indent=1, default=str))
            lines.append("```")
            lines.append("")
            continue
        lines.append("| Case | Plan (table: type / key / est. rows) | Extra | First run | Warm median | Rows read (next + rnd_next) | Sort merge passes |")
        lines.append("| --- | --- | --- | --- | --- | --- | --- |")
        for r in experiment["results"]:
            steps = []
            extras = []
            for step in r["explain"]:
                steps.append(f"{step.get('table')}: {step.get('type')} / {step.get('key')} / {step.get('rows')}")
                if step.get("Extra"):
                    extras.append(step["Extra"])
            counters = r["counters"]
            rows_read = counters.get("Handler_read_next", 0) + counters.get("Handler_read_rnd_next", 0)
            lines.append(f"| {r['label']} | {' ; '.join(steps)} | {' ; '.join(extras)} | {ms(r['first_run_s'])} | "
                         f"{ms(r['warm_median_s'])} | {rows_read:,} | {counters.get('Sort_merge_passes', '')} |")
        lines.append("")
        for r in experiment["results"]:
            lines.append(f"**EXPLAIN ANALYZE: {r['label']}**")
            lines.append("")
            lines.append("```text")
            lines.append(r["explain_analyze"])
            lines.append("```")
            lines.append("")

    with open(MD_PATH, "w") as f:
        f.write("\n".join(lines))
    print("Wrote", MD_PATH)


def lambda_free_sort_key(key):
    # Sort "E2" before "E10" by comparing the number after the "E"
    return int(key[1:])


if __name__ == "__main__":
    main()
