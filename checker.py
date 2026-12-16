"""Checks that the C++ program prints the same thing as the Python program."""


def normalize(text):
    """Ignore line-ending differences and trailing spaces or blank lines."""
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").split("\n")]
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines)


def outputs_match(python_output, cpp_output):
    """True if both outputs are identical after normalizing."""
    return normalize(python_output) == normalize(cpp_output)
