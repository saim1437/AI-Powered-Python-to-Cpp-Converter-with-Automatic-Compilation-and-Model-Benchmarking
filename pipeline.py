"""The full process: LLM converts, compiler builds, both programs run, outputs are compared."""

import os
import sys

from llm_client import ask, extract_code
from prompts import build_convert_messages, build_fix_message
from compiler import compile_cpp, describe_command
from timing import measure, speedup
from checker import outputs_match
from system_info import retrieve_system_info

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
TIMEOUT = 10  # seconds allowed for each run

_system_summary = None


def get_system_summary():
    """Short description of the user's machine (collected once, then reused)."""
    global _system_summary
    if _system_summary is None:
        try:
            info = retrieve_system_info()
            _system_summary = {
                "os": info["os"]["system"],
                "arch": info["os"]["arch"],
                "cpu": info["cpu"]["brand"],
                "logical_cores": info["cpu"]["cores_logical"],
            }
        except Exception:
            _system_summary = {}
    return _system_summary


def convert_and_test(python_code, model, input_text="", max_retries=2, runs=3,
                     workdir=OUTPUT_DIR):
    """Convert Python to C++, compile (with retries), then compare output and speed."""
    result = {
        "model": model, "compiled": False, "retries": 0, "matched": False,
        "python_time": None, "cpp_time": None, "speedup": None,
        "cpp_code": "", "python_output": "", "cpp_output": "",
        "binary": None, "status": "",
    }
    messages = build_convert_messages(python_code, get_system_summary(), describe_command())

    # Step 1: ask the LLM, compile, and send compiler errors back if it fails
    error = ""
    for attempt in range(max_retries + 1):
        try:
            reply = ask(model, messages)
        except Exception as e:
            result["status"] = f"LLM error: {e}"
            return result
        cpp_code = extract_code(reply)
        result["cpp_code"] = cpp_code

        ok, binary, error = compile_cpp(cpp_code, workdir)
        if ok:
            result["compiled"], result["binary"] = True, binary
            break
        if attempt < max_retries:
            result["retries"] += 1
            messages.append({"role": "assistant", "content": reply})
            messages.append({"role": "user", "content": build_fix_message(error)})

    if not result["compiled"]:
        result["status"] = f"Compilation failed after {result['retries']} retries.\n{error}"
        return result

    # Step 2: run the Python code and the binary on the same input
    py_file = os.path.join(workdir, "program.py")
    with open(py_file, "w", encoding="utf-8") as f:
        f.write(python_code)
    py_run, py_time = measure([sys.executable, py_file], input_text, runs, TIMEOUT)
    cpp_run, cpp_time = measure([os.path.abspath(binary)], input_text, runs, TIMEOUT)
    result["python_output"], result["cpp_output"] = py_run["output"], cpp_run["output"]
    result["python_time"], result["cpp_time"] = py_time, cpp_time

    if py_run["timed_out"] or py_run["returncode"] != 0:
        result["status"] = "Compiled, but the Python code itself failed or timed out.\n" + py_run["error"][-500:]
        return result
    if cpp_run["timed_out"] or cpp_run["returncode"] != 0:
        result["status"] = "Compiled, but the C++ program crashed or timed out."
        return result

    # Step 3: compare outputs and calculate speedup
    result["matched"] = outputs_match(py_run["output"], cpp_run["output"])
    if result["matched"]:
        result["speedup"] = speedup(py_time, cpp_time)
        result["status"] = (f"Compiled (retries used: {result['retries']}). "
                            f"Outputs match. Speedup: {result['speedup']:.1f}x")
    else:
        result["status"] = (f"Compiled (retries used: {result['retries']}), "
                            "but the outputs DO NOT match.")
    return result
