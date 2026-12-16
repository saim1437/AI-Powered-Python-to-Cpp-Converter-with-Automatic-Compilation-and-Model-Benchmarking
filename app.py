"""Gradio web interface: one tab to convert code, one tab to run and view the benchmark."""

import inspect
import os
import pandas as pd
import gradio as gr

import benchmark
from llm_client import MODEL_NAMES
from pipeline import convert_and_test

TOTAL_PROGRAMS = max(1, len(benchmark.list_samples()))

DEFAULT_CODE = """total = 0
for i in range(3000):
    for j in range(3000):
        total += (i * j) % 7
print(total)
"""

EXAMPLES = [
    [DEFAULT_CODE],
    ["""def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)

print(fib(32))
"""],
    ["""n = 5_000_000
sieve = [True] * (n + 1)
sieve[0] = sieve[1] = False
for i in range(2, int(n ** 0.5) + 1):
    if sieve[i]:
        for j in range(i * i, n + 1, i):
            sieve[j] = False
print(sum(sieve))
"""],
]


#  backend (unchanged)

def on_convert(python_code, input_text, model, retries):
    """Run the full pipeline and return everything the Convert tab displays."""
    r = convert_and_test(python_code, model, input_text, int(retries))
    timing = ""
    if r["python_time"] is not None:
        timing = f"Python: {r['python_time']:.3f}s   C++: {r['cpp_time']:.4f}s"
        if r["speedup"]:
            timing += f"   Speedup: {r['speedup']:.1f}x"
    files = [p for p in (os.path.join(os.path.dirname(r["binary"] or ""), "main.cpp"), r["binary"])
             if p and os.path.exists(p)]
    return r["cpp_code"], r["status"], r["python_output"], r["cpp_output"], timing, files


def show_results(df):
    """Turn a results table into the summary, the full table and the two charts."""
    fig1, fig2 = benchmark.make_charts(df)
    return benchmark.summarize(df), df, fig1, fig2


def on_run_benchmark(models, retries, runs, num_programs, progress=gr.Progress()):
    """Run the benchmark from the interface (this can take a while)."""
    if not models:
        gr.Warning("Pick at least one model.")
        return pd.DataFrame(), pd.DataFrame(), None, None
    df = benchmark.run_benchmark(
        models, int(retries), int(runs),
        on_progress=lambda done, total, text: progress(done / total, desc=text),
        num_programs=int(num_programs),
    )
    return show_results(df)


def on_load_results():
    """Show the results saved by an earlier benchmark run."""
    if not os.path.exists(benchmark.RESULTS_FILE):
        gr.Info("No saved results yet. Run the benchmark first.")
        return pd.DataFrame(), pd.DataFrame(), None, None
    return show_results(pd.read_csv(benchmark.RESULTS_FILE))


# frontend

GREEN = "#0b8a5d"
GREEN_DARK = "#08724b"
GREEN_SOFT = "#e3f4ec"
PAGE = "#efe6e0"
BORDER = "#cdbfb3"

# One set of colors, applied to light and dark so the app always looks the same.
LIGHT = dict(
    body_background_fill=PAGE,
    body_text_color="#1c1917",
    body_text_color_subdued="#6b625b",
    background_fill_primary="#ffffff",
    background_fill_secondary="#f8f3ef",
    border_color_primary=BORDER,
    color_accent=GREEN,
    color_accent_soft=GREEN_SOFT,
    block_background_fill="#ffffff",
    block_border_color=BORDER,
    block_border_width="1.5px",
    block_radius="16px",
    block_shadow="0 1px 2px rgba(60, 40, 20, 0.05)",
    block_label_background_fill="#ffffff",
    block_label_text_color="#44403c",
    block_title_text_color="#1c1917",
    input_background_fill="#ffffff",
    input_border_color="#c2b3a6",
    input_border_color_focus=GREEN,
    input_radius="12px",
    input_border_width="1.5px",
    code_background_fill="#ffffff",
    button_large_radius="12px",
    button_small_radius="10px",
    button_primary_background_fill=GREEN,
    button_primary_background_fill_hover=GREEN_DARK,
    button_primary_border_color=GREEN,
    button_primary_text_color="#ffffff",
    button_secondary_background_fill="#ffffff",
    button_secondary_background_fill_hover=GREEN_SOFT,
    button_secondary_border_color=BORDER,
    button_secondary_text_color="#1c1917",
    slider_color=GREEN,
    checkbox_background_color="#ffffff",
    checkbox_border_color="#a89888",
    checkbox_background_color_selected=GREEN,
    checkbox_border_color_selected=GREEN,
    checkbox_label_background_fill_selected=GREEN_SOFT,
    checkbox_label_border_color_selected=GREEN,
    checkbox_label_text_color_selected="#0b6b45",
    table_even_background_fill="#ffffff",
    table_odd_background_fill="#faf6f3",
    table_border_color=BORDER,
)

base_theme = gr.themes.Base(
    primary_hue=gr.themes.colors.emerald,
    neutral_hue=gr.themes.colors.stone,
    font=[gr.themes.GoogleFont("Inter"), "ui-sans-serif", "system-ui", "sans-serif"],
    font_mono=[gr.themes.GoogleFont("JetBrains Mono"), "ui-monospace", "monospace"],
)
# Some settings (color_accent, the radius values) have no _dark version, so skip those.
DARK = {key + "_dark": value for key, value in LIGHT.items() if hasattr(base_theme, key + "_dark")}
theme = base_theme.set(**LIGHT, **DARK)

CSS = """
.gradio-container { max-width: 1180px !important; margin: 0 auto !important; }
footer { display: none !important; }

#hero-wrap { background: transparent !important; border: none !important; box-shadow: none !important; }
#hero { display: flex; justify-content: center; align-items: center; gap: 28px;
        padding: 26px 0 14px; text-align: center; }
#hero h1 { font-size: 2.4rem; font-weight: 800; letter-spacing: -0.02em;
           margin: 0 0 6px; color: #1c1917; }
#hero p { margin: 0; font-size: 1.1rem; color: #57534e; }
#hero svg { flex: none; }

button[role="tab"] { font-weight: 600; font-size: 1rem; }
button[role="tab"][aria-selected="true"] { color: #1c1917; border-color: #0b8a5d; }

#python-box:focus-within, #cpp-box:focus-within {
    border-color: #0b8a5d !important; box-shadow: 0 0 0 2px rgba(11, 138, 93, 0.25); }

#python-box, #cpp-box { min-height: 340px; }
#python-box .cm-editor, #python-box .cm-scroller,
#cpp-box .cm-editor, #cpp-box .cm-scroller { min-height: 300px; }
#python-box .cm-editor, #cpp-box .cm-editor { max-height: 480px; }
#python-box .cm-scroller, #cpp-box .cm-scroller { overflow: auto; }

/* Code colors: Gradio's light-on-dark syntax colors, darkened to read on white */
#python-box .cm-line, #cpp-box .cm-line { filter: brightness(0.62) saturate(1.5); }

/* Clear boundaries around cards and text fields */
.gradio-container .block { border: 1.5px solid #cdbfb3 !important; }
.gradio-container textarea, .gradio-container input[type="text"],
.gradio-container input[type="number"] { border: 1.5px solid #c2b3a6 !important;
                                         border-radius: 10px !important;
                                         background: #faf6f3 !important; }
.gradio-container textarea:focus, .gradio-container input[type="text"]:focus {
    border-color: #0b8a5d !important; box-shadow: 0 0 0 2px rgba(11, 138, 93, 0.2) !important; }
#hero-wrap { border: none !important; }

/* Model picker: a visible box with a green arrow so it looks clickable */
#model-box .wrap { background: #f8f3ef !important; border: 1.5px solid #c9bbb0 !important;
                   border-radius: 12px !important; cursor: pointer; }
#model-box .wrap:hover { border-color: #0b8a5d !important; }
#model-box .wrap:focus-within { border-color: #0b8a5d !important;
                                box-shadow: 0 0 0 2px rgba(11, 138, 93, 0.25) !important; }
#model-box input { font-weight: 600; cursor: pointer; }
#model-box .icon-wrap { color: #0b8a5d !important; width: 22px !important; }

#convert-btn { font-size: 1.05rem; font-weight: 700; padding: 14px 0; }
#status-box textarea { font-weight: 500; }

@media (max-width: 720px) {
    #hero svg { display: none; }
    #hero h1 { font-size: 1.7rem; }
}
"""

# Pages open in light mode no matter what the system theme is.
JS = """
() => {
    const url = new URL(window.location);
    if (url.searchParams.get('__theme') !== 'light') {
        url.searchParams.set('__theme', 'light');
        window.location.replace(url.href);
    }
}
"""

HERO_HTML = """
<div id="hero">
  <svg width="64" height="64" viewBox="0 0 64 64" aria-label="Python logo">
    <g>
      <path d="M30 4C18 4 18 9 18 9V16H31V18H12C12 18 4 17 4 30C4 43 11 42 11 42H16V36C16 36 15.700 29 23 29H35C35 29 41 29 41 23V10C41 10 42 4 30 4Z" fill="#3776ab"/>
      <circle cx="25" cy="10.500" r="2.200" fill="#ffffff"/>
    </g>
    <g transform="rotate(180 32 32)">
      <path d="M30 4C18 4 18 9 18 9V16H31V18H12C12 18 4 17 4 30C4 43 11 42 11 42H16V36C16 36 15.700 29 23 29H35C35 29 41 29 41 23V10C41 10 42 4 30 4Z" fill="#ffd43b"/>
      <circle cx="25" cy="10.500" r="2.200" fill="#ffffff"/>
    </g>
  </svg>
  <div>
    <h1>Python to C++ Converter</h1>
    <p>Paste Python code, pick a model, and get compiled, tested C++.</p>
  </div>
  <svg width="64" height="64" viewBox="0 0 64 64" aria-label="C++ logo">
    <polygon points="32,3 59,18 59,46 32,61 5,46 5,18" fill="#00599c"/>
    <text x="32" y="40" text-anchor="middle" font-family="Inter, Arial, sans-serif"
          font-size="21" font-weight="800" fill="#ffffff">C++</text>
  </svg>
</div>
"""

# Gradio 6 takes theme, css and js in launch(); older versions take them in Blocks().
STYLE = dict(theme=theme, css=CSS, js=JS)
STYLE_IN_LAUNCH = "theme" in inspect.signature(gr.Blocks.launch).parameters


# layout

with gr.Blocks(title="Python to C++ Converter", **({} if STYLE_IN_LAUNCH else STYLE)) as demo:
    gr.HTML(HERO_HTML, elem_id="hero-wrap")

    with gr.Tab("Convert"):
        with gr.Row(equal_height=False):
            with gr.Column(scale=1):
                python_box = gr.Code(label="Python code", language="python",
                                     value=DEFAULT_CODE, lines=16, elem_id="python-box")
                input_box = gr.Textbox(
                    label="Program input (optional)", lines=2,
                    placeholder="Only needed if your program reads from standard input")
                with gr.Row():
                    model_box = gr.Dropdown(MODEL_NAMES, value=MODEL_NAMES[0], label="Model",
                                            elem_id="model-box")
                    retries_box = gr.Slider(0, 3, value=2, step=1,
                                            label="Max retries on compile error")
                convert_btn = gr.Button("Convert, compile and test", variant="primary",
                                        elem_id="convert-btn")
                gr.Examples(EXAMPLES, inputs=[python_box], label="Try an example")

            with gr.Column(scale=1):
                with gr.Tabs():
                    with gr.Tab("Code"):
                        cpp_box = gr.Code(label="Generated C++ code", language="cpp",
                                          lines=16, elem_id="cpp-box")
                    with gr.Tab("Output"):
                        with gr.Row():
                            py_out_box = gr.Textbox(label="Python output", lines=5)
                            cpp_out_box = gr.Textbox(label="C++ output", lines=5)
                        timing_box = gr.Textbox(label="Timing")
                        files_box = gr.File(label="Download C++ file and binary",
                                            file_count="multiple")
                status_box = gr.Textbox(label="Status", lines=3, elem_id="status-box")

        convert_btn.click(
            on_convert,
            [python_box, input_box, model_box, retries_box],
            [cpp_box, status_box, py_out_box, cpp_out_box, timing_box, files_box],
        )

    with gr.Tab("Benchmark"):
        with gr.Row(equal_height=False):
            with gr.Column(scale=2):
                models_box = gr.CheckboxGroup(MODEL_NAMES, value=benchmark.DEFAULT_MODELS,
                                              label="Models to compare")
            with gr.Column(scale=2):
                with gr.Row():
                    bench_retries = gr.Slider(0, 3, value=2, step=1, label="Max retries")
                    bench_runs = gr.Slider(1, 5, value=3, step=1,
                                           label="Timing runs per program")
                    bench_programs = gr.Slider(1, TOTAL_PROGRAMS, value=TOTAL_PROGRAMS, step=1,
                                               label="Number of programs")
        with gr.Row():
            run_btn = gr.Button("Run benchmark", variant="primary")
            load_btn = gr.Button("Load saved results")
        summary_table = gr.Dataframe(label="Summary per model")
        with gr.Row():
            accuracy_plot = gr.Plot(show_label=False)
            speedup_plot = gr.Plot(show_label=False)
        detail_table = gr.Dataframe(label="All conversions")
        outputs = [summary_table, detail_table, accuracy_plot, speedup_plot]
        run_btn.click(on_run_benchmark,
                      [models_box, bench_retries, bench_runs, bench_programs], outputs)
        load_btn.click(on_load_results, None, outputs)

if __name__ == "__main__":
    demo.launch(inbrowser=True, **(STYLE if STYLE_IN_LAUNCH else {}))
