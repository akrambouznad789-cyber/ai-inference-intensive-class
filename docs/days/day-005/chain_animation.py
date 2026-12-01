"""Draw the chain parameters → memory → speed of Lab 1 as a slow GIF, one step per frame.

Run from this folder: python chain_animation.py
Writes parameters_memory_speed.gif (animated) and parameters_memory_speed.png (the last frame, for readers who turn motion off).
The numbers come from speed_vs_bandwidth_bound.csv, measured in day-005.ipynb.
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "../../../style"))
from charte import COULEURS, STYLE_SOMBRE, charger_charte  # noqa: E402

PAGE_BACKGROUND = "#1D1D21"     # --fond of the pages
CARD_SURFACE = "#25252C"        # --surface of the pages
RAM_AVAILABLE_GB = 3.35         # before the first run, step 1 of the notebook
BANDWIDTH_BOUND_GB_PER_S = 51.2
SECONDS_PER_STEP = [3, 6, 6, 6, 9]   # slow enough to read each step

ways = pd.read_csv(HERE / "speed_vs_bandwidth_bound.csv")
numpy_way, ollama_way = ways.iloc[0], ways.iloc[1]
colors = COULEURS["sombre"]
COLUMNS = [  # (column title, colour, numbers of that way, x of the column centre)
    ("numpy, float32", colors["troisieme"], numpy_way, 27),
    ("Ollama, Q4_K_M", colors["second"], ollama_way, 73),
]
BOX_WIDTH = 42


def draw_box(axes, x, y, height, value, edge_color, note=None):
    axes.add_patch(plt.Rectangle((x - BOX_WIDTH / 2, y - height / 2), BOX_WIDTH, height,
                                 facecolor=CARD_SURFACE, edgecolor=edge_color, linewidth=1.8))
    value_y = y + 1.6 if note else y
    axes.text(x, value_y, value, ha="center", va="center", fontsize=17, weight="medium", color=colors["texte"])
    if note:
        axes.text(x, y - 2.4, note, ha="center", va="center", fontsize=11, color=colors["secondaire"])


def draw_step_title(axes, y, title, formula, is_new_step):
    axes.text(4, y, title, ha="left", va="center", fontsize=13, weight="medium",
              color=colors["texte"] if is_new_step else colors["secondaire"])
    axes.text(4, y - 3.1, formula, ha="left", va="center", fontsize=11, color=colors["secondaire"])


def draw_step(step):
    """Step 0 shows the parameters; each next step adds one link of the chain; step 4 adds the conclusion."""
    figure, axes = plt.subplots(figsize=(8, 8.8), dpi=100)
    figure.subplots_adjust(0, 0, 1, 1)
    axes.set_xlim(0, 100)
    axes.set_ylim(0, 100)
    axes.axis("off")

    for title, color, _way, x in COLUMNS:
        axes.text(x, 96.5, title, ha="center", va="center", fontsize=14, weight="medium", color=color)

    draw_step_title(axes, 91, "PARAMETERS", "the weights W, read from the model file", step == 0)
    for _title, color, _way, x in COLUMNS:
        draw_box(axes, x, 81.5, 7, "3.21 billion", color)

    if step >= 1:
        draw_step_title(axes, 73, "1. MEMORY PER TOKEN", "size = parameters × bits per weight ÷ 8", step == 1)
        for _title, color, way, x in COLUMNS:
            fits = way["GB read per token"] < RAM_AVAILABLE_GB
            room = f"fits in the {RAM_AVAILABLE_GB} GB free" if fits else f"does not fit in {RAM_AVAILABLE_GB} GB free"
            draw_box(axes, x, 61.5, 10, f"{way['GB read per token']:.2f} GB", color,
                     f"{way['bits per weight']:g} bits, {room}")

    if step >= 2:
        draw_step_title(axes, 52, "2. THEORETICAL BOUND",
                        f"{BANDWIDTH_BOUND_GB_PER_S} GB/s ÷ size: every token reads all the weights once", step == 2)
        for _title, color, way, x in COLUMNS:
            draw_box(axes, x, 41.5, 7, f"≤ {way['theoretical bound (tokens/s)']:.1f} tokens/s", color)

    if step >= 3:
        draw_step_title(axes, 32, "3. ON THIS LAPTOP", "the speed reached while writing", step == 3)
        for _title, color, way, x in COLUMNS:
            how = way["how the speed was found"].split(" ")[0].rstrip(",")
            draw_box(axes, x, 20.5, 10, f"{way['speed (tokens/s)']:.1f} tokens/s", color,
                     f"{how}, {way['share of the bound (%)']:.0f}% of the bound")

    if step >= 4:
        bytes_ratio = numpy_way["GB read per token"] / ollama_way["GB read per token"]
        speed_ratio = ollama_way["speed (tokens/s)"] / numpy_way["speed (tokens/s)"]
        axes.text(50, 8.5, f"Both read the RAM at {numpy_way['GB/s really read']:.0f} to "
                  f"{ollama_way['GB/s really read']:.0f} GB/s: about half the pipe.",
                  ha="center", va="center", fontsize=13, color=colors["texte"])
        axes.text(50, 3.5, f"{bytes_ratio:.1f}× fewer bytes per token  →  {speed_ratio:.0f}× more tokens per second",
                  ha="center", va="center", fontsize=14, weight="medium", color=colors["second"])

    figure.canvas.draw()
    frame = Image.frombuffer("RGBA", figure.canvas.get_width_height(), figure.canvas.buffer_rgba()).convert("RGB")
    plt.close(figure)
    return frame


charger_charte()
with plt.style.context(STYLE_SOMBRE):
    plt.rcParams["figure.facecolor"] = PAGE_BACKGROUND
    frames = [draw_step(step) for step in range(len(SECONDS_PER_STEP))]

frames[-1].save(HERE / "parameters_memory_speed.png")
shared_palette = frames[-1].quantize(colors=128)          # the last frame holds every colour: one palette, no flicker
palette_frames = [frame.quantize(palette=shared_palette) for frame in frames]
palette_frames[0].save(HERE / "parameters_memory_speed.gif", save_all=True, append_images=palette_frames[1:],
                       duration=[seconds * 1000 for seconds in SECONDS_PER_STEP], loop=0, optimize=True)
print(f"written: parameters_memory_speed.gif ({len(frames)} steps, {sum(SECONDS_PER_STEP)} s) and the last frame as PNG")
