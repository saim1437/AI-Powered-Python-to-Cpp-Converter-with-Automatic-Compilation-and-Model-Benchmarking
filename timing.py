"""Measures how long a program takes to run."""

import statistics
from runner import run_command


def measure(cmd, input_text="", runs=3, timeout=10):
    """Run cmd several times. Returns (first run result, median time in seconds)."""
    results = []
    for _ in range(runs):
        r = run_command(cmd, input_text, timeout)
        results.append(r)
        if r["timed_out"] or r["returncode"] != 0:
            break  # no point repeating a failing program
    return results[0], statistics.median(r["seconds"] for r in results)


def speedup(python_time, cpp_time):
    """How many times faster the C++ binary is than the Python script."""
    return python_time / max(cpp_time, 1e-6)
