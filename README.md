# Python to C++ Converter with Automatic Compilation and Model Benchmarking

Paste Python code, pick an LLM, and the app converts it to C++, compiles it into a binary, checks that it prints the same output as the Python code, and measures the speedup. A benchmark compares different LLMs on 10 sample programs.

## How it works

1. The user pastes Python code and picks a model in the Gradio interface.
2. The app reads the user's system (OS, CPU) and builds a prompt for the LLM.
3. The LLM returns C++ code, which is saved as main.cpp.
4. The code is compiled with g++ or clang++. If compilation fails, the compiler error is sent back to the LLM and it tries again (up to 2 retries by default).
5. The Python script and the binary run on the same input with a 10 second timeout, and their outputs are compared.
6. Each program is run 3 times and the median time is used to calculate the speedup. The time is the whole process time for both programs, and compile time and LLM time are not included.

## Installation

1. Install Python 3.10 or newer.
2. Install a C++ compiler: g++ (Linux, or MinGW on Windows) or clang++ (macOS: run `xcode-select --install`).
3. Install the packages:

   pip install -r requirements.txt

4. For local models, install Ollama from https://ollama.com and pull a model:

   ollama pull qwen2.5-coder

5. For hosted models, copy `.env.example` to `.env` and add the free API keys you want to use (GROQ_API_KEY, OPENROUTER_API_KEY). Ollama needs no key.

## Running

Start the app:

   python app.py

Run the benchmark from the command line:

   python benchmark.py --models qwen2.5-coder openai/gpt-oss-120b --retries 2 --runs 3

The benchmark can also be run from the Benchmark tab in the app. Results are saved in the results folder (results.csv, accuracy_chart.png, speedup_chart.png).

## Project files

- app.py: Gradio interface (Convert tab and Benchmark tab)
- pipeline.py: the full process from conversion to speedup
- llm_client.py: model list, API clients, and code extraction from the reply
- prompts.py: prompts sent to the LLM
- compiler.py: compiles the C++ code
- runner.py: runs a program safely with a timeout
- timing.py: measures median runtime and speedup
- checker.py: compares the two outputs
- system_info.py: collects OS, CPU and compiler details
- benchmark.py: runs all samples on all models, makes the summary and charts
- samples: the 10 benchmark Python programs (the dataset)

## Dataset

The dataset is the 10 programs in the samples folder: fibonacci, prime sieve, bubble sort, matrix multiplication, collatz, gcd sum, pi approximation, knapsack, vowel count and nested sum. They are small, have no input, and always print the same output.

## Models

Pretrained models only, no training is done. Default benchmark models: qwen2.5-coder (local, via Ollama) and openai/gpt-oss-120b (hosted, via Groq). Other models can be added in llm_client.py.

## Metrics

- Compiled %: programs that compiled (including after retries)
- Accuracy %: programs whose C++ output matched the Python output
- Average retries: compile-error retries used
- Average speedup: Python time divided by C++ time, only for programs with matching output

## Limitations

- Only small single-file programs. Programs that need heavy libraries (pandas, Django) are not supported.
- Matching output on the tested input does not prove the C++ is correct for every input.
- The generated code is executed on your machine, so only convert code you trust.
- Results depend on the model and can change between runs.
- Free API limits restrict how many conversions can be run.
