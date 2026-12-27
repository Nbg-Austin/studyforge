# StudyForge

[![checks](https://github.com/Nbg-Austin/studyforge/actions/workflows/ci.yml/badge.svg)](https://github.com/Nbg-Austin/studyforge/actions/workflows/ci.yml) [![MIT license](https://img.shields.io/badge/license-MIT-61e9ff.svg)](LICENSE)

> Local-first exam OS for students who want a short, focused study loop.

StudyForge turns a messy course list into a small daily loop: **recall → feedback → spaced review → group challenge**. It runs on your own computer, keeps personal progress in the browser, and works without an AI key or cloud account.

![StudyForge preview](docs/preview.svg)

## Why it exists

Most study tools either feel like a blank note app or push you into endless flashcard maintenance. StudyForge starts with the smallest useful loop for exam season:

1. Start a five-question sprint.
2. Answer before reading the explanation.
3. Let the next review date adapt to your result.
4. Keep mistakes visible until they are recalled correctly.
5. Join a room when you want friendly competition.

## Features

- **Local-first by default**. Name, progress, mistakes, schedule and streak stay in browser `localStorage`.
- **Active recall**. Multiple-choice questions show explanations only after an answer.
- **Spaced review**. Correct answers move through 1 / 3 / 7 / 14-day intervals. Wrong answers return immediately.
- **120 starter questions**. 100 original higher-mathematics questions cover limits, derivatives and integrals through indefinite integrals.
- **Study rooms**. A tiny Python server provides optional room rankings through SQLite.
- **Progress export**. Download a JSON copy of local progress at any time.
- **PWA shell**. The interface and demo decks can be cached for an offline first pass.
- **Cooper coach adapter**. If Austin AI Workbench is running locally, the quiz can ask Cooper for a short explanation.
- **Accessible interaction**. Keyboard-focus styles, semantic buttons and reduced-motion support are included.

## Quick start

Requires Python 3.10 or newer.

```powershell
python server.py
```

Open http://127.0.0.1:8787/.

For a trusted home network demo:

```powershell
python server.py --host 0.0.0.0 --port 8787
```

The server stores ranking attempts in `study.db`, which is ignored by Git. No original course files are included in this repository.

## Project layout

```text
studyforge/
├─ index.html              # UI and browser-side study loop
├─ server.py               # small standard-library API server
├─ data/questions.json     # reviewed starter deck
├─ data/materials.json     # anonymous demo material index
├─ manifest.json           # installable web app metadata
├─ sw.js                   # small offline cache
├─ tests/                  # data and server contract checks
└─ docs/                   # screenshots and design notes
```

## Question-bank boundary

The question bank is an open study starter, not an official university exam bank. Check your teacher's slides and assigned textbook before treating an explanation as exam policy. Contributions should include a topic, answer, explanation and a source note when the question comes from a real course.

## Privacy and safety

- The public repository contains no API keys, personal course paths or original private documents.
- The local server has no authentication. Use it on `127.0.0.1` or a trusted LAN only.
- The optional Cooper endpoint forwards only the current question and selected answer to the local AI Workbench URL.

## Development

```powershell
python -m unittest discover -s tests -v
python -m py_compile server.py
```

Useful contribution ideas include better calculus explanations, chemistry and anatomy decks with sources, a real FSRS implementation, and a teacher import format.

## License

MIT. See LICENSE.

