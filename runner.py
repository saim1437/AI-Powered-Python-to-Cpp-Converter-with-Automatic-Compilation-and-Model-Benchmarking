"""Runs a program (Python script or compiled binary) safely with a timeout."""

import subprocess
import time


def run_command(cmd, input_text="", timeout=10):
    """Run cmd once. Returns output, error text, return code, timeout flag and seconds taken."""
    start = time.perf_counter()
    try:
        r = subprocess.run(
            cmd, input=input_text, capture_output=True, text=True,
            errors="replace", timeout=timeout,
        )
        return {"output": r.stdout, "error": r.stderr, "returncode": r.returncode,
                "timed_out": False, "seconds": time.perf_counter() - start}
    except subprocess.TimeoutExpired:
        return {"output": "", "error": "Timed out", "returncode": -1,
                "timed_out": True, "seconds": float(timeout)}
    except OSError as e:
        return {"output": "", "error": str(e), "returncode": -1,
                "timed_out": False, "seconds": 0.0}
