# AI Inference Intensive Class

A 140-day intensive class on running models on your own hardware: memory, quantization, serving, mixture of experts, up to a private appliance measured before and after. Theory first, one page per day, a lab every 5 to 10 days.

**Site: https://akrambouznad789-cyber.github.io/ai-inference-intensive-class/**

**Progress: 11 days published out of 140.**

Sister class: the [Applied AI Intensive Class](https://github.com/akrambouznad789-cyber/applied-ai-intensive-class), run in parallel on the same day number. Both start from the [home page of the path](https://akrambouznad789-cyber.github.io/roadmap-ia/).

## One day

Each day follows the same order:

1. **Notions**: theory first, with a diagram, a worked numeric example and pseudo-code, then the exact passage of a reference source.
2. **Demo**: an interactive page that shows the idea.
3. **Practice, in my words**: a measurement on this laptop (memory, latency or tokens per second) and its figure, then what was done and understood, in a few sentences.

Every number on these pages ran on this laptop or on a named, measured target; a theoretical bound is labeled as such.

## The route

| Phase | Days | Content | Status |
|---|---|---|---|
| 1 · Foundations & the machine | 1 to 16 | the mental model of a model, parameters and memory, Linux and the shell, CPU vs GPU, memory hierarchy, roofline | In progress |
| 2 · Running models | 17 to 40 | engines and formats (GGUF, llama.cpp, Ollama), the inference loop, sampling, quantization | Upcoming |
| 3 · Attention & serving | 41 to 70 | attention and the KV cache, serving behind an API, batching, comparing engines, profiling | Upcoming |
| 4 · The frontier | 71 to 98 | mixture of experts, offloading across GPU, RAM and SSD, speculative decoding, GPU kernels in miniature, reading research | Upcoming |
| 5 · Production & edge | 99 to 122 | Docker and reproducibility, observability, porting one model to several targets | Upcoming |
| 6 · Capstone | 123 to 140 | sizing a private system, the appliance measured before and after, final defense | Upcoming |

## Main sources

- Philip Kiely, *Inference Engineering* (Baseten Books), free online.
- [inference-engineering.com](https://inference-engineering.com), 16 guides.
- Classic papers, each cited on the day it is used.

## Repository

| Folder | Content |
|---|---|
| `docs/` | The site: the 140-day route, then one page per day (`docs/days/`) |
| `gabarits/` | The template of a day page |
| `style/` | The figure style |
| `outils/`, `tests/` | Pre-publication checks and page screenshots, with their tests (comments in French) |

## Data and weights

No raw data and no model weights in this repository: only small CSV results, the source, the license and the download command.

Layout, demos and notebook code: the AI assistant. Notebook runs, measurements on this laptop and words: Akram.
