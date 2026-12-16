"""Runs every sample program through every chosen model and reports the results."""

import argparse
import glob
import os
import tempfile

import matplotlib
matplotlib.use("Agg")  # draw charts without opening a window
import matplotlib.pyplot as plt
import pandas as pd

from pipeline import convert_and_test, BASE_DIR

SAMPLES_DIR = os.path.join(BASE_DIR, "samples")
RESULTS_DIR = os.path.join(BASE_DIR, "results")
RESULTS_FILE = os.path.join(RESULTS_DIR, "results.csv")
DEFAULT_MODELS = ["qwen2.5-coder", "openai/gpt-oss-120b"]


def list_samples():
    """All sample programs, sorted by file name."""
    return sorted(glob.glob(os.path.join(SAMPLES_DIR, "*.py")))


def run_benchmark(models, retries=2, runs=3, on_progress=None, num_programs=None):
    """Convert the samples with each model. Returns a table with one row per conversion.
    num_programs: use only the first N samples (all of them if None)."""
    samples = list_samples()
    if num_programs:
        samples = samples[:int(num_programs)]
    os.makedirs(RESULTS_DIR, exist_ok=True)
    total = len(samples) * len(models)
    rows = []
    for model in models:
        for path in samples:
            name = os.path.splitext(os.path.basename(path))[0]
            if on_progress:
                on_progress(len(rows), total, f"{model}: {name}")
            with open(path, encoding="utf-8") as f:
                code = f.read()
            with tempfile.TemporaryDirectory() as tmp:  # keep each run in its own folder
                r = convert_and_test(code, model, "", retries, runs, workdir=tmp)
            rows.append({
                "model": model, "program": name, "compiled": r["compiled"],
                "retries": r["retries"], "matched": r["matched"],
                "python_time": r["python_time"], "cpp_time": r["cpp_time"],
                "speedup": r["speedup"], "note": r["status"].split("\n")[0],
            })
            pd.DataFrame(rows).to_csv(RESULTS_FILE, index=False)  # save after every row
    if on_progress:
        on_progress(total, total, "Done")
    return pd.DataFrame(rows)


def summarize(df):
    """One row per model: compile rate, accuracy (matched outputs), retries and speedup."""
    out = []
    for model, g in df.groupby("model", sort=False):
        matched = g[g["matched"] == True]
        out.append({
            "model": model,
            "programs": len(g),
            "compiled_%": round(100 * (g["compiled"] == True).mean(), 1),
            "accuracy_%": round(100 * (g["matched"] == True).mean(), 1),
            "avg_retries": round(g["retries"].mean(), 2),
            "avg_speedup_x": round(matched["speedup"].mean(), 1) if len(matched) else 0.0,
        })
    return pd.DataFrame(out)


def make_charts(df):
    """Chart 1: compile rate and accuracy per model. Chart 2: speedup per program."""
    summary = summarize(df)

    fig1, ax1 = plt.subplots(figsize=(7, 4))
    summary.set_index("model")[["compiled_%", "accuracy_%"]].plot(kind="bar", ax=ax1)
    ax1.set_ylabel("Percent of programs")
    ax1.set_ylim(0, 110)
    ax1.set_title("Compile rate and accuracy per model")
    ax1.tick_params(axis="x", rotation=0)
    fig1.tight_layout()

    fig2, ax2 = plt.subplots(figsize=(9, 4.5))
    ok = df[df["matched"] == True]
    if len(ok):
        ok.pivot(index="program", columns="model", values="speedup").plot(kind="bar", ax=ax2)
        ax2.set_ylabel("Speedup (x faster than Python)")
        ax2.tick_params(axis="x", rotation=45)
    else:
        ax2.text(0.5, 0.5, "No program produced matching output", ha="center")
    ax2.set_title("Speedup per program (only programs with matching output)")
    fig2.tight_layout()
    return fig1, fig2


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Benchmark LLMs on Python to C++ conversion")
    parser.add_argument("--models", nargs="+", default=DEFAULT_MODELS)
    parser.add_argument("--retries", type=int, default=2)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--programs", type=int, default=None,
                        help="how many sample programs to use (default: all)")
    args = parser.parse_args()

    table = run_benchmark(args.models, args.retries, args.runs,
                          on_progress=lambda d, t, text: print(f"[{d}/{t}] {text}"),
                          num_programs=args.programs)
    print(summarize(table).to_string(index=False))
    chart1, chart2 = make_charts(table)
    chart1.savefig(os.path.join(RESULTS_DIR, "accuracy_chart.png"), dpi=150)
    chart2.savefig(os.path.join(RESULTS_DIR, "speedup_chart.png"), dpi=150)
    print(f"Saved results and charts in {RESULTS_DIR}")
