# MathWhiz (PlusMinus) — Adversarial Search AI Game

[![CI](https://github.com/IceColdMartini/MathWhiz/actions/workflows/ci.yml/badge.svg)](https://github.com/IceColdMartini/MathWhiz/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![GUI](https://img.shields.io/badge/GUI-Tkinter-green)
![Audio](https://img.shields.io/badge/Audio-Pygame-orange)
![Algorithm](https://img.shields.io/badge/AI-Minimax%20%2B%20Alpha--Beta-red)
![License](https://img.shields.io/badge/License-MIT-lightgrey)

**MathWhiz** (originally proposed as *PlusMinus*) is a turn-based strategic arithmetic game developed for **CSE4110: Artificial Intelligence Laboratory**. Players compete against an adversarial AI agent powered by **Minimax with Alpha-Beta Pruning**, balancing point accumulation with targeted opponent penalties across two shared arrays of signed integers.

---

## Table of Contents


- [Game Rules & Mechanics](#game-rules--mechanics)
- [AI Architecture & Heuristic](#ai-architecture--heuristic)
- [Features](#features)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Running Tests](#running-tests)
- [Evolution & Archived Prototypes](#evolution--archived-prototypes)
- [Authors](#authors)
- [License](#license)

---

## Game Rules & Mechanics

The game board consists of two randomly generated arrays of signed integers (default: 9 elements each, values in $[-50, 55]$):

1. **Score (Addition) Array** — Positive and negative integers added to your own score.
2. **Subtraction Array** — Positive and negative integers subtracted from every opponent's score.

### Turn Flow (3-Player Mode: AI vs. Player 1 vs. Player 2)
On each turn, the active player must:
1. Pick one unselected number $a$ from the **Score Array**:
   $$\text{Score}_{\text{self}} \leftarrow \text{Score}_{\text{self}} + a$$
2. Pick one unselected number $s$ from the **Subtraction Array**:
   $$\text{Score}_{\text{opponent}} \leftarrow \text{Score}_{\text{opponent}} - s \quad \forall\, \text{opponent} \neq \text{self}$$

> **Strategic Twist:** Because both arrays contain negative values, selecting a negative number from the Subtraction Array actually *adds* points to your opponents, forcing players to plan ahead and avoid getting trapped with unfavorable remaining tiles.

The game ends once all elements in both arrays have been selected. The participant with the highest final score wins.

---

## AI Architecture & Heuristic

The AI agent models the 3-player turn cycle (`AI → Player 1 → Player 2 → AI`) as an adversarial game tree solved via **Depth-Limited Minimax with Alpha-Beta Pruning**:

- **Maximizing Node (`player = 0`):** The AI maximizes its lead over both human opponents.
- **Minimizing Nodes (`player ∈ {1, 2}`):** Both human players are modeled conservatively as minimizing the AI's net advantage.
- **Evaluation Heuristic:**
  $$h(s) = \text{Score}_{\text{AI}} - \left(\text{Score}_{\text{Player 1}} + \text{Score}_{\text{Player 2}}\right)$$

### Difficulty Scaling
Search depth scales logarithmically with board size $N$:

| Difficulty | Search Depth ($d$) | Behavior |
| :--- | :--- | :--- |
| **Easy** | $0$ | Greedy single-ply evaluation |
| **Medium** | $\lceil \frac{1}{2}\log_2 N \rceil$ | Short-horizon lookahead |
| **Hard** | $\lceil \log_2 N \rceil$ | Deep multi-turn adversarial lookahead |

---

## Features

- **Interactive Tkinter GUI** with custom canvas artwork and color-coded player dashboards.
- **Selectable Difficulty & Starting Player** (Player 1, Player 2, or AI).
- **Real-Time AI Hint Engine** that computes optimal moves on demand for the active human player.
- **Audio Feedback & Mute Toggle** via `pygame.mixer` (with graceful silent fallback if audio assets are absent).
- **Automated Test Suite & CI** via `pytest` and GitHub Actions across Python 3.10–3.12.

---

## Project Structure

```text
MathWhiz/
├── .github/workflows/ci.yml     # GitHub Actions CI pipeline
├── run.py                       # Main entry point
├── src/
│   ├── ai_engine.py             # Minimax + Alpha-Beta Pruning & game logic
│   └── gui.py                   # Cross-platform Tkinter + Pygame interface
├── tests/
│   └── test_ai_engine.py        # Unit & Alpha-Beta equivalence tests
├── assets/
│   ├── images/                  # Background artwork and UI icons
│   └── audio/                   # Sound effects
├── docs/
│   └── PlusMinus_Proposal.pptx  # Original course presentation slides
└── archive/                     # Early CLI/GUI prototypes & reference scripts
