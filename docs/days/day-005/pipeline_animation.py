"""Draw the inference pipeline of Days 1 to 5 as a slow, smooth GIF.

Run from this folder: python pipeline_animation.py
Writes inference_pipeline.gif and inference_pipeline.png (the last frame, for readers who turn motion off).
The numbers are those of llama3.2:3b on this laptop (Days 2 to 5); the question and the first tokens of the
answer come from day-005.ipynb. Each frame is drawn at twice its size, then shrunk, so text and motion stay smooth.
"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
STYLE_FOLDER = (HERE / "../../../style").resolve()
sys.path.insert(0, str(STYLE_FOLDER))
from charte import COULEURS  # noqa: E402

WIDTH, HEIGHT = 1200, 750
SUPERSAMPLE = 2
FRAME_MS = 40                                   # 25 frames per second while something moves

colors = COULEURS["sombre"]
BACKGROUND, SURFACE, TRACK = "#1D1D21", "#25252C", "#3A3A44"   # --fond, --surface, --filet of the pages
TEXT, MUTED, LINE = colors["texte"], colors["secondaire"], colors["neutre"]
WEIGHT, CONTEXT = colors["troisieme"], colors["second"]          # the weights W in blue, x in mint


def mix(color, other, share):
    """`color` with `share` of `other` mixed in, as an RGB tuple."""
    first, second = ImageColor.getrgb(color), ImageColor.getrgb(other)
    return tuple(round(a + (b - a) * share) for a, b in zip(first, second))


WEIGHT_LEFT_ON_DISK = mix(WEIGHT, SURFACE, 0.7)    # the file stays on the disk once copied
WEIGHT_BEING_READ = mix(WEIGHT, TEXT, 0.45)        # a weight whose copy just left for the CPU
CONTEXT_DIM = mix(CONTEXT, BACKGROUND, 0.55)


def load_font(weight, size):
    return ImageFont.truetype(str(STYLE_FOLDER / "polices" / f"Overpass-{weight}.ttf"), size * SUPERSAMPLE)


FONTS = {"step": load_font("Medium", 18), "title": load_font("Medium", 36), "subtitle": load_font("Regular", 24),
         "label": load_font("Medium", 25), "note": load_font("Regular", 21), "token": load_font("Medium", 24),
         "big": load_font("Medium", 30)}
MEASURE = ImageDraw.Draw(Image.new("RGB", (1, 1)))

# Layout, in pixels of the final image
STATIONS = {"disk": (48, 318), "ram": (465, 735), "cpu": (882, 1152)}   # left and right edge of each box
STATION_TOP, STATION_BOTTOM = 196, 436
PIPE_Y = 316
LABEL_ABOVE_Y, LABEL_BELOW_Y = 286, 346
GRID_SQUARE, GRID_PITCH = 30, 38                # 20 squares stand for the 3.21 billion weights
MINI_SQUARE, MINI_PITCH = 14, 19                # the same 20 squares once inside the CPU
TRACK_LEFT, TRACK_RIGHT, TRACK_TOP, TRACK_BOTTOM = 40, 860, 556, 624
STRIP_Y, CHIP_HEIGHT, CHIP_PADDING, CHIP_GAP, FIRST_CHIP_LEFT = 590, 46, 16, 10, 56
CONNECTOR_X = 1120                              # where x enters the CPU
LEGEND_Y = 680

QUESTION_TOKENS = ["Why", "is", "the", "sky", "blue", "?"]
ANSWER_TOKENS = ["The", "sky", "appears"]       # the start of the answer in day-005.ipynb
STEPS = [
    ("THE SETUP", "Where the model sits, and what moves", "llama3.2:3b on this laptop: a disk, the RAM, the CPU, and x"),
    ("STEP 1 OF 7", "1. The model is a file of numbers", "3.21 billion weights × 5.03 bits ÷ 8 = 2.02 GB on the disk"),
    ("STEP 2 OF 7", "2. Loaded once, from the disk into RAM",
     "2.02 GB of weights (2.55 GB with the context) fit in the 3.35 GB free"),
    ("STEP 3 OF 7", "3. The question becomes x", "x is the text so far: the only thing that changes"),
    ("STEP 4 OF 7", "4. Every token: all the weights travel to the CPU",
     "2.02 GB per token, through a pipe of 51.2 GB/s at most"),
    ("STEP 5 OF 7", "5. The CPU computes x @ W and predicts one token",
     "the token joins x; the weights W have not changed"),
    ("STEP 6 OF 7", "6. Again, for every new token", "the whole 2.02 GB travels again for “sky”, then “appears”"),
    ("STEP 7 OF 7", "7. So the memory sets the speed", "51.2 GB/s ÷ 2.02 GB = 25 tokens/s at most (a theoretical bound)"),
]
ACTIVE = [{"disk", "ram", "cpu", "x"}, {"disk"}, {"disk", "ram"}, {"x"}, {"ram", "cpu", "x"}, {"cpu", "x"},
          {"ram", "cpu", "x"}, set()]


def center_x(station):
    left, right = STATIONS[station]
    return (left + right) / 2


def grid_cells(station):
    return [(center_x(station) + (column - 2) * GRID_PITCH, STATION_TOP + 92 + row * GRID_PITCH)
            for row in range(4) for column in range(5)]


DISK_CELLS, RAM_CELLS = grid_cells("disk"), grid_cells("ram")
CPU_CELLS = [(center_x("cpu") + (column - 2) * MINI_PITCH, STATION_TOP + 82 + row * MINI_PITCH)
             for row in range(4) for column in range(5)]
PIPE_START, PIPE_END = (STATIONS["ram"][1] + 14, PIPE_Y), (STATIONS["cpu"][0] - 4, PIPE_Y)
CHIP_BIRTH = (center_x("cpu"), STATION_TOP + 112)


def ease(progress):
    """Cubic ease-in-out: starts and stops gently."""
    progress = min(max(progress, 0.0), 1.0)
    return 4 * progress ** 3 if progress < 0.5 else 1 - (-2 * progress + 2) ** 3 / 2


def chip_width(words):
    return MEASURE.textlength(words, font=FONTS["token"]) / SUPERSAMPLE + 2 * CHIP_PADDING


def chip_lefts(tokens):
    lefts, left = [], FIRST_CHIP_LEFT
    for words in tokens:
        lefts.append(left)
        left += chip_width(words) + CHIP_GAP
    return lefts


def answer_slot_center(answer_index):
    tokens = QUESTION_TOKENS + ANSWER_TOKENS[:answer_index + 1]
    return chip_lefts(tokens)[-1] + chip_width(tokens[-1]) / 2, STRIP_Y


def point_on_path(path, fraction):
    """The point at `fraction` of the length of a polyline."""
    lengths = [math.dist(a, b) for a, b in zip(path, path[1:])]
    distance = fraction * sum(lengths)
    for (start, end), length in zip(zip(path, path[1:]), lengths):
        if distance <= length:
            share = distance / length
            return start[0] + (end[0] - start[0]) * share, start[1] + (end[1] - start[1]) * share
        distance -= length
    return path[-1]


def train_of_weights(elapsed, travel, stagger):
    """The 20 weights are read in order, row by row: each one lights up in RAM while a copy of it
    flows through the pipe into the CPU, where the copies fill a small grid."""
    moving, being_read, arrived = [], set(), 0
    for cell in range(20):
        progress = (elapsed - cell * stagger) / travel
        if progress <= 0:
            continue
        if progress >= 1:
            arrived += 1
            continue
        x, y = point_on_path([PIPE_START, PIPE_END, CPU_CELLS[cell]], ease(progress))
        moving.append((x, y, MINI_SQUARE))
        if progress < 0.3:
            being_read.add(cell)
    return {"train": moving, "being_read": being_read, "in_cpu": arrived}


def scene(step, **changes):
    """Everything drawn in one frame; each step starts from what the previous steps left on screen."""
    state = {"step": step, "load": 1.0 if step >= 2 else 0.0, "question": [1.0 if step >= 3 else 0.0] * 6,
             "answers": 0, "train": [], "being_read": set(), "in_cpu": 0, "cpu_label": "", "chip": None,
             "badge": step == 7}
    state.update(changes)
    return state


class Frame:
    """A canvas drawn at SUPERSAMPLE times the final size; every coordinate is given in final pixels."""

    def __init__(self):
        self.image = Image.new("RGB", (WIDTH * SUPERSAMPLE, HEIGHT * SUPERSAMPLE), BACKGROUND)
        self.pen = ImageDraw.Draw(self.image)

    @staticmethod
    def scaled(points):
        return [(x * SUPERSAMPLE, y * SUPERSAMPLE) for x, y in points]

    def rounded(self, left, top, right, bottom, radius, fill=None, outline=None, width=0):
        self.pen.rounded_rectangle(self.scaled([(left, top), (right, bottom)]), radius=radius * SUPERSAMPLE,
                                   fill=fill, outline=outline, width=round(width * SUPERSAMPLE))

    def square(self, x, y, size, fill):
        half = size / 2
        self.pen.rectangle(self.scaled([(x - half, y - half), (x + half, y + half)]), fill=fill)

    def dot(self, x, y, radius, fill=None, outline=None, width=0):
        self.pen.ellipse(self.scaled([(x - radius, y - radius), (x + radius, y + radius)]), fill=fill,
                         outline=outline, width=round(width * SUPERSAMPLE))

    def text(self, x, y, words, font, fill, anchor="lm"):
        self.pen.text((x * SUPERSAMPLE, y * SUPERSAMPLE), words, font=FONTS[font], fill=fill, anchor=anchor)

    def arrow(self, points, color, width):
        (x0, y0), (x1, y1) = points[-2], points[-1]
        length = math.dist((x0, y0), (x1, y1))
        along_x, along_y = (x1 - x0) / length, (y1 - y0) / length
        head_length, head_half_width = 3.5 * width + 8, 2 * width + 5
        base = (x1 - along_x * head_length, y1 - along_y * head_length)
        self.pen.line(self.scaled([*points[:-1], base]), fill=color, width=round(width * SUPERSAMPLE), joint="curve")
        self.pen.polygon(self.scaled([(x1, y1),
                                      (base[0] - along_y * head_half_width, base[1] + along_x * head_half_width),
                                      (base[0] + along_y * head_half_width, base[1] - along_x * head_half_width)]),
                         fill=color)

    def chip(self, left, center_y, words, is_answer):
        right = left + chip_width(words)
        self.rounded(left, center_y - CHIP_HEIGHT / 2, right, center_y + CHIP_HEIGHT / 2, 10,
                     fill=CONTEXT if is_answer else SURFACE, outline=CONTEXT, width=2)
        self.text((left + right) / 2, center_y + 1, words, "token", BACKGROUND if is_answer else TEXT, "mm")

    def finished(self):
        return self.image.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)


def station_note(station, state):
    step = state["step"]
    if station == "disk":
        return "stores the model file" if step == 0 else "model.gguf: 2.02 GB"
    if station == "ram":
        if step == 0:
            return "working memory: 3.35 GB free"
        return "holds W: 2.02 GB" if state["load"] >= 1 else "3.35 GB free"
    return "does the math" if step < 4 else "computes x @ W"


def draw(state):
    frame, step = Frame(), state["step"]
    active = ACTIVE[step]

    # header: where we are, then what happens
    step_label, title, subtitle = STEPS[step]
    frame.text(48, 46, step_label, "step", MUTED)
    for index in range(7):
        x = WIDTH - 48 - (6 - index) * 24
        if index + 1 <= step:
            frame.dot(x, 46, 6, fill=CONTEXT)
        else:
            frame.dot(x, 46, 6, outline=LINE, width=2)
    frame.text(48, 94, title, "title", TEXT)
    frame.text(48, 140, subtitle, "subtitle", MUTED)

    # the three stations
    for station, (left, right) in STATIONS.items():
        lit = station in active
        frame.rounded(left, STATION_TOP, right, STATION_BOTTOM, 14, fill=SURFACE,
                      outline=TEXT if lit else LINE, width=2.5 if lit else 1.5)
        frame.text(center_x(station), STATION_TOP + 34, station.upper(), "label", TEXT if lit else MUTED, "mm")
        frame.text(center_x(station), STATION_BOTTOM + 30, station_note(station, state), "note", MUTED, "mm")

    # the two links: disk to RAM once, RAM to CPU for every token
    load_lit = step == 2
    frame.arrow([(STATIONS["disk"][1] + 12, PIPE_Y), (STATIONS["ram"][0] - 12, PIPE_Y)], TEXT if load_lit else LINE, 2.5)
    frame.text((STATIONS["disk"][1] + STATIONS["ram"][0]) / 2, LABEL_ABOVE_Y, "once", "note",
               TEXT if load_lit else MUTED, "mm")
    pipe_color = CONTEXT if step == 7 else TEXT if step in (4, 6) else LINE
    pipe_middle = (STATIONS["ram"][1] + STATIONS["cpu"][0]) / 2
    frame.arrow([(STATIONS["ram"][1] + 12, PIPE_Y), (STATIONS["cpu"][0] - 12, PIPE_Y)], pipe_color,
                5 if step == 7 else 3.5)
    frame.text(pipe_middle, LABEL_ABOVE_Y, "every token", "note", TEXT if step in (4, 6, 7) else MUTED, "mm")
    frame.text(pipe_middle, LABEL_BELOW_Y, "≤ 51.2 GB/s", "note", CONTEXT if step == 7 else MUTED, "mm")

    # x: the text so far, on its track, read by the CPU
    x_lit = "x" in active
    frame.text(48, TRACK_TOP - 24, "x, the text so far", "label", CONTEXT)
    frame.rounded(TRACK_LEFT, TRACK_TOP, TRACK_RIGHT, TRACK_BOTTOM, 14, outline=CONTEXT if x_lit else TRACK,
                  width=2 if x_lit else 1.5)
    frame.arrow([(TRACK_RIGHT, STRIP_Y), (CONNECTOR_X, STRIP_Y), (CONNECTOR_X, STATION_BOTTOM + 10)],
                CONTEXT if x_lit else CONTEXT_DIM, 2.5)

    # the weights: on the disk, sliding into RAM once, then read from RAM for every token
    load = state["load"]
    for cell, (x, y) in enumerate(DISK_CELLS):
        frame.square(x, y, GRID_SQUARE, WEIGHT if load == 0 else WEIGHT_LEFT_ON_DISK)
    if 0 < load < 1:
        for (x0, y0), (x1, y1) in zip(DISK_CELLS, RAM_CELLS):
            frame.square(x0 + (x1 - x0) * load, y0 + (y1 - y0) * load, GRID_SQUARE, WEIGHT)
    if load >= 1:
        for cell, (x, y) in enumerate(RAM_CELLS):
            frame.square(x, y, GRID_SQUARE, WEIGHT_BEING_READ if cell in state["being_read"] else WEIGHT)
    for rank in range(state["in_cpu"]):
        frame.square(*CPU_CELLS[rank], MINI_SQUARE, WEIGHT)
    if state["cpu_label"]:
        frame.text(center_x("cpu"), STATION_TOP + 196, state["cpu_label"], "big", TEXT, "mm")
    for x, y, size in state["train"]:
        frame.square(x, y, size, WEIGHT)

    # the tokens of x: the question slides in, the answers land one by one
    tokens = QUESTION_TOKENS + ANSWER_TOKENS[:state["answers"]]
    for index, (left, words) in enumerate(zip(chip_lefts(tokens), tokens)):
        appear = state["question"][index] if index < len(QUESTION_TOKENS) else 1.0
        if appear > 0:
            frame.chip(left, STRIP_Y + (1 - ease(appear)) * 28, words, is_answer=index >= len(QUESTION_TOKENS))
    if state["chip"] is not None:
        words, x, y = state["chip"]
        frame.chip(x - chip_width(words) / 2, y, words, is_answer=True)

    # legend, and the measured speed at the end
    frame.square(56, LEGEND_Y, 16, WEIGHT)
    frame.text(74, LEGEND_Y, "W, the weights: never change", "note", MUTED)
    frame.rounded(390, LEGEND_Y - 8, 406, LEGEND_Y + 8, 3, outline=CONTEXT, width=2)
    frame.text(416, LEGEND_Y, "x: grows by one token at a time", "note", MUTED)
    if state["badge"]:
        frame.rounded(STATIONS["cpu"][0], 640, STATIONS["cpu"][1], 720, 12, fill=SURFACE, outline=CONTEXT, width=2)
        frame.text(center_x("cpu"), 668, "13.2 tokens/s", "big", CONTEXT, "mm")
        frame.text(center_x("cpu"), 699, "measured on this laptop", "note", MUTED, "mm")
    return frame.finished()


def token_in_flight(step, answer_index, words, progress):
    """The predicted token, on its way from the CPU to the end of x."""
    goal, share = answer_slot_center(answer_index), ease(progress)
    return scene(step, answers=answer_index, chip=(words, CHIP_BIRTH[0] + (goal[0] - CHIP_BIRTH[0]) * share,
                                                   CHIP_BIRTH[1] + (goal[1] - CHIP_BIRTH[1]) * share))


def build_timeline():
    """(state, milliseconds) for every frame: long holds to read, short smooth motions between them."""
    timeline = []

    def hold(state, seconds):
        timeline.append((state, round(seconds * 1000)))

    def move(seconds, state_at):
        count = max(1, round(seconds * 1000 / FRAME_MS))
        for index in range(1, count + 1):
            timeline.append((state_at(seconds * index / count), FRAME_MS))

    hold(scene(0), 5.5)
    hold(scene(1), 4.5)
    hold(scene(2, load=0.0), 1.2)                                   # read the title before anything moves
    move(1.4, lambda t: scene(2, load=ease(t / 1.4) if t < 1.4 else 1.0))
    hold(scene(2), 3.5)
    hold(scene(3, question=[0.0] * 6), 1.0)
    move(1.35, lambda t: scene(3, question=[min(1.0, max(0.0, (t - 0.2 * i) / 0.3)) for i in range(6)]))
    hold(scene(3), 3.5)

    for index, words in enumerate(ANSWER_TOKENS):
        first = index == 0
        stream_step, predict_step = (4, 5) if first else (6, 6)
        travel, stagger = (0.8, 0.06) if first else (0.5, 0.035)
        hold(scene(stream_step, answers=index), 1.6 if first else 0.5)
        move(travel + 19 * stagger,
             lambda t, i=index, s=stream_step, tr=travel, st=stagger: scene(s, answers=i, **train_of_weights(t, tr, st)))
        hold(scene(stream_step, answers=index, in_cpu=20, cpu_label="x @ W"), 1.6 if first else 0.6)
        if first:
            hold(scene(predict_step, answers=index, in_cpu=20, cpu_label="x @ W"), 1.4)   # read the new title
        hold(scene(predict_step, answers=index, chip=(words, *CHIP_BIRTH)), 1.0 if first else 0.45)
        flight = 1.0 if first else 0.7
        move(flight, lambda t, i=index, w=words, s=predict_step, d=flight: token_in_flight(s, i, w, t / d))
        hold(scene(predict_step, answers=index + 1), 3.2 if first else 1.0)

    hold(scene(7, answers=len(ANSWER_TOKENS)), 8.0)
    return timeline


def build_palette(timeline):
    """One palette for every frame, learned from a sample of them: no flicker, no dithering noise."""
    sample = [draw(state) for state, _milliseconds in timeline[::12]] + [draw(timeline[-1][0])]
    stacked = Image.new("RGB", (WIDTH, HEIGHT * len(sample)))
    for index, image in enumerate(sample):
        stacked.paste(image, (0, index * HEIGHT))
    return stacked.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)


timeline = build_timeline()
palette = build_palette(timeline)
frames = (draw(state).quantize(palette=palette, dither=Image.Dither.NONE) for state, _milliseconds in timeline)
first_frame = next(frames)
first_frame.save(HERE / "inference_pipeline.gif", save_all=True, append_images=frames, loop=0, disposal=1,
                 duration=[milliseconds for _state, milliseconds in timeline], optimize=False)
draw(timeline[-1][0]).save(HERE / "inference_pipeline.png")
total_seconds = sum(milliseconds for _state, milliseconds in timeline) / 1000
print(f"written: inference_pipeline.gif ({len(timeline)} frames, {total_seconds:.0f} s) and its last frame as PNG")
