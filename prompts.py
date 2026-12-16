"""All prompts sent to the LLM."""

SYSTEM_PROMPT = """You convert Python code into C++ code.
Rules:
- Respond with C++ code only, in one code block.
- The C++ program must print exactly the same output as the Python code.
- Use C++17 and the standard library only.
- Use 64-bit integers (long long) where Python integers could be larger than 32 bits.
- Read from standard input if the Python code does.
- Make the code as fast as reasonably possible without changing the output."""


def build_convert_messages(python_code, system_summary, compile_command):
    """First request: Python code plus details about the user's machine."""
    user = f"""Convert this Python program to C++.

System information: {system_summary}
It will be compiled with: {compile_command}

Python code:
```python
{python_code}
```
Respond with the C++ code only."""
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user},
    ]


def build_fix_message(error_text):
    """Follow-up request sent when the C++ code failed to compile."""
    return f"""That code failed to compile. Compiler error:
{error_text}
Return the full corrected C++ code only."""
