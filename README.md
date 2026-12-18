
# 🔥 Roast My Code // Terminal

> **Facts from compilers. Personality from AI.**
> A cyberpunk desktop app that statically analyses your code with real tools, then has a local LLM roast it, using only the bugs that were actually found.

Built by **Raj Patel** (BTech CSE) with Python, PyWebView and a local Ollama model.

---

## Table of Contents

1. [Overview](#overview)
2. [Features](#features)
3. [How It Works](#how-it-works)
4. [Project Structure](#project-structure)
5. [Requirements](#requirements)
6. [Installation](#installation)
7. [Running the App](#running-the-app)
8. [Using the App](#using-the-app)
9. [Scoring and Ranks](#scoring-and-ranks)
10. [Roast Personas](#roast-personas)
11. [Graceful Degradation](#graceful-degradation)
12. [Configuration](#configuration)
13. [Troubleshooting](#troubleshooting)
14. [Limitations](#limitations)
15. [Roadmap](#roadmap)
16. [Author](#author)

---

## Overview

Most "AI code review" tools let a language model guess at your bugs, and models hallucinate. **Roast My Code** splits the job in two:

| Stage | Name | Job | Powered by |
|-------|------|-----|-----------|
| 1 | **Truth Layer** | Finds real problems, with line numbers, severity and a suggested fix | Python `ast`, Ruff, gcc/g++, an HTML/CSS/JS heuristic parser |
| 2 | **Vibe Layer** | Turns those verified findings into a funny roast in a chosen persona | Local Ollama (`llama3.2`), or a rule-based offline generator |

The LLM never decides what is wrong. It only rephrases what Stage 1 verified. Everything runs on your own machine: no cloud, no API keys, no accounts.

## Features

- **Four languages:** Python, C, C++, and HTML/CSS/JS
- **Real analysis:** Python `ast` plus Ruff, real `gcc`/`g++` syntax checks, and an HTML tag and brace tracker
- **Code Integrity Gauge:** a 0–100 health score
- **Rank stamp:** S, A, B, C or F rank with a title (e.g. *COMPILER HAZARD*)
- **Four roast personas**, selected with an intensity slider
- **Clickable diagnostics:** click a card to jump to the exact line in the editor; flagged lines are marked in the gutter
- **Works offline:** falls back automatically if Ollama, Ruff or gcc is missing
- **Cyberpunk HUD:** three-pane layout with a scrollable diagnostics panel and Web Audio sound effects
- **Built-in samples:** a broken and a clean sample for every language

## How It Works

```
 ┌──────────────┐  window.pywebview.api.roast_code(code, lang, intensity)
 │  HUD (JS)    │ ─────────────────────────────────────────────┐
 │  index.html  │                                              ▼
 │  style.css   │                                  ┌──────────────────────┐
 │  script.js   │                                  │  main.py (API bridge)│
 └──────▲───────┘                                  └──────────┬───────────┘
        │ merged report (issues, score, rank, roast)          │
        │                                      ┌──────────────┴─────────────┐
        │                                      ▼                            ▼
        │                          ┌─────────────────────┐    ┌──────────────────────┐
        └──────────────────────────│ Stage 1: linters.py │    │ Stage 2: roaster.py  │
                                   │ ast · Ruff · gcc    │ ─► │ Ollama / offline     │
                                   │ HTML heuristics     │    │ persona + rank       │
                                   └─────────────────────┘    └──────────────────────┘
```

1. You paste code and press **ROAST MY CODE**.
2. JavaScript calls `roast_code()` in Python through the PyWebView bridge.
3. **Stage 1** produces a list of issues (`line`, `severity`, `code`, `message`, `fix`) and a health score.
4. **Stage 2** builds a prompt from the top 6 issues and the first 1,500 characters of your code, asks Ollama for a roast, and strips code fences and quotes from the reply. If that fails, it uses the offline generator.
5. The merged report goes back to the HUD, which renders the roast, gauge, rank and diagnostic cards.

### Stage 1 in detail

| Language | What runs |
|----------|-----------|
| **Python** | 3 passes: `ast.parse` for syntax errors, an `ast.walk` pass for risky patterns (e.g. `eval`, bare `except`), and Ruff (`--isolated --no-cache --select F,E4,E7,E9`) for undefined names, unused imports and more |
| **C / C++** | `gcc` / `g++` with `-fsyntax-only -Wall -Wextra`; output parsed by regex into issues |
| **HTML/CSS/JS** | Heuristic parser tracking unclosed or mismatched tags and unbalanced braces/brackets |

### Stage 2 in detail

| Setting | Value |
|---------|-------|
| Model | Auto-detected (default `llama3.2:latest`) |
| Temperature | 0.8 |
| Max tokens | 320 |
| Keep-alive | 10 minutes |
| Timeout | 3 s connect, 90 s read |
| Streaming | Off |

## Project Structure

```
roast-my-code/
├── main.py              # Entry point + JS↔Python API bridge (PyWebView)
├── core/
│   ├── linters.py       # Stage 1: Truth Layer (Python, C/C++, Web analyzers)
│   └── roaster.py       # Stage 2: Vibe Layer (Ollama, personas, offline roasts, ranks)
└── ui/
    ├── index.html       # Three-pane HUD markup
    ├── style.css        # Cyberpunk theme and responsive grid
    └── script.js        # UI logic, samples, sound effects, bridge calls
```

> `core/` needs an `__init__.py` only if your Python setup requires it. Namespace packages work on Python 3.3+.

## Requirements

**Required**

- Python **3.9+**
- [`pywebview`](https://pywebview.flowrl.com/)
- [`requests`](https://pypi.org/project/requests/)

**Recommended (the app still runs without them)**

| Tool | Enables |
|------|---------|
| [Ruff](https://docs.astral.sh/ruff/) | Richer Python diagnostics |
| `gcc` / `g++` | Real C/C++ compiler diagnostics |
| [Ollama](https://ollama.com/) with `llama3.2` | AI-written roasts |

PyWebView uses the OS web engine: WebView2 on Windows, WebKit on macOS, and GTK/WebKit or Qt on Linux.

## Installation

```bash
# 1. Get the project
git clone <your-repo-url> roast-my-code
cd roast-my-code

# 2. (Optional) virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Python dependencies
pip install pywebview requests ruff

# 4. (Optional) local LLM
#    Install Ollama from https://ollama.com, then:
ollama pull llama3.2
```

Check the optional tools:

```bash
ruff --version
gcc --version
g++ --version
ollama list
```

## Running the App

```bash
# Make sure Ollama is running (optional, for AI roasts)
ollama serve

# Launch the desktop app
python main.py
```

A 1360×840 window titled **ROAST MY CODE // TERMINAL** opens.

## Using the App

1. **Pick a language** in the Control Deck (left): Python, C (GCC), C++ (G++) or HTML/CSS/JS.
2. **Set the roast intensity** with the slider (1 to 4).
3. **Paste code** into the Code Altar (centre), or use *Load Broken Sample Code* / *Load Clean S-Rank Code*.
4. Press **🔥 ROAST MY CODE**.
5. Read the verdict in the **Roast & Diagnostics** panel (right): rank stamp, AI roast, and diagnostic cards.
6. **Click any diagnostic card** to jump to its line in the editor.
7. *Purge Editor* clears everything. The 🔊 SFX pill toggles sound.

**Status pills** in the header:

| Pill | Meaning |
|------|---------|
| `TRUTH LAYER: READY` | Stage 1 analyzers are available |
| `LOCAL AI: ONLINE` | Ollama is reachable and a model was found |
| `LOCAL AI: FALLBACK SYNTH` | Ollama is unavailable, so the offline roast generator is used |

## Scoring and Ranks

The health score starts at **100** and loses points per issue, never going below 0:

| Severity | Penalty |
|----------|---------|
| CRITICAL | −35 |
| ERROR | −20 |
| WARNING | −8 |
| INFO | −3 |

| Rank | Title | Condition |
|------|-------|-----------|
| **S** | Flawless Architect | Score 100 and no issues |
| **A** | Production Worthy | Score ≥ 85, no CRITICAL |
| **B** | Spaghetti Survivor | Score ≥ 65, no CRITICAL |
| **C** | Bug Factory | Score ≥ 40 |
| **F** | Compiler Hazard | Anything lower |

## Roast Personas

| Level | Persona | Style |
|-------|---------|-------|
| 1 | Gentle Mentor | Warm, encouraging, light humour |
| 2 | Sarcastic Senior Dev | Dry, 3 AM pull-request sarcasm |
| 3 | Gordon Ramsay | Kitchen-disaster metaphors |
| 4 | Emotional Damage | Maximalist cyberpunk AI overlord |

The system prompt tells the model to write 3 to 5 punchy sentences, mention the real line numbers, and **not invent errors that are not listed**.

## Graceful Degradation

| If this fails… | …the app does this |
|----------------|--------------------|
| Ruff is not installed | Falls back to AST-only checks and says so in the analyzer label |
| gcc / g++ not found | A heuristic C/C++ scanner takes over |
| Ollama offline or no model | Rule-based offline roast; the AI pill shows FALLBACK |
| LLM slow or empty reply | Gives up after 90 s and uses the offline roast |
| An analyzer crashes | Shows an `ANALYZER_CRASH` card instead of freezing |
| Python backend throws | Shows an `APP_ERR` card and a message in the roast box |

## Configuration

Edit the constants at the top of `core/roaster.py`:

```python
OLLAMA_BASE_URL = "http://localhost:11434"
DEFAULT_MODEL   = "llama3.2:latest"
```

Temperature, token limit, keep-alive and timeouts are set in `generate_roast()`. Scratch files for compilers are written to your OS temp folder under `roast_my_code_workspace/`.

## Troubleshooting

| Problem | Fix |
|---------|-----|
| Pill says **FALLBACK SYNTH** | Run `ollama serve` and `ollama pull llama3.2`, then restart the app |
| First AI roast is slow | The model loads on first use; keep-alive then holds it for 10 minutes. A smaller model also helps |
| C/C++ shows only heuristic results | Install gcc/g++ and make sure it is on your `PATH` |
| Python shows AST-only results | `pip install ruff` |
| Window is blank or fails to open (Linux) | Install a PyWebView backend, e.g. `pip install pywebview[qt]` or the GTK/WebKit packages |
| `[FATAL] UI file missing` | Run `python main.py` from the project folder so `ui/index.html` is found |
| Right panel doesn't scroll | Use the latest `style.css`. The grid needs `minmax(0, 1fr)` rows and `overflow: hidden` |

## Limitations

- HTML/CSS/JS checks are heuristic, not a full parser, so edge cases can be missed
- Python with a syntax error is reported one syntax error at a time; Ruff cannot lint broken code
- Only four languages (Java and TypeScript are not covered yet)
- `llama3.2` can be slow on a CPU, and joke quality varies
- Local desktop app: no accounts, no history, no sharing

## Roadmap

- Additional languages (Java, TypeScript)
- Faster responses (streaming and smaller or quantised models)
- Roast history and export
- Packaging as a standalone executable

## Author

**Raj Patel**, BTech Computer Science Engineering

Built as a project combining static analysis, compiler diagnostics, desktop IPC and local LLM prompt design.
