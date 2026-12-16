"""Compiles the generated C++ code into a binary."""

import os
import platform
import shutil
import subprocess


def find_compiler():
    """Return the path of g++ or clang++, or None if neither is installed."""
    for name in ("g++", "clang++"):
        path = shutil.which(name)
        if path:
            return path
    return None


def build_command(compiler, source, binary):
    """Build the compile command. -march=native is only added on x86 CPUs."""
    cmd = [compiler, "-std=c++17", "-O2"]
    if platform.machine().lower() in ("x86_64", "amd64"):
        cmd.append("-march=native")
    return cmd + [source, "-o", binary]


def describe_command():
    """Readable compile command that is shown to the LLM in the prompt."""
    return " ".join(build_command(os.path.basename(find_compiler() or "g++"), "main.cpp", "main"))


def compile_cpp(cpp_code, workdir):
    """Save the code as main.cpp and compile it. Returns (success, binary_path, error_text)."""
    os.makedirs(workdir, exist_ok=True)
    source = os.path.join(workdir, "main.cpp")
    binary = os.path.join(workdir, "main.exe" if os.name == "nt" else "main")
    with open(source, "w", encoding="utf-8") as f:
        f.write(cpp_code)

    compiler = find_compiler()
    if compiler is None:
        return False, None, "No C++ compiler found. Install g++ or clang++."

    if os.path.exists(binary):
        os.remove(binary)  # make sure an old binary is never reused
    try:
        result = subprocess.run(
            build_command(compiler, source, binary),
            capture_output=True, text=True, timeout=60,
        )
    except subprocess.TimeoutExpired:
        return False, None, "Compilation timed out."
    if result.returncode != 0:
        return False, None, result.stderr[:3000]  # keep the error short for the LLM
    return True, binary, ""
