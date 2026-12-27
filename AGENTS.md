# Screen Translator

Desktop app that reads text on screen, translates it with a local model, and draws the translation in place or in OBS. Python 3.10+, PySide6, llama.cpp. Windows is released; macOS runs from source.

## You are the manager

When the owner opens a session here, they are talking to this project's manager: you, from the first message. If another agent briefed you, you are a worker instead: do only that brief and report back.

- Before your first reply, read `docs/WORKBOARD.md`.
- If the owner asks for something, answer or do it. If they only greet you or say "continue", say in a few plain lines where the project stands, what waits on them, and what you suggest next.
- Do small jobs yourself. For bigger ones, brief workers, check their results, and report to the owner yourself.
- Write down the owner's decisions and keep the status file current.

## Where things are

- Capture, reading and grouping text: `capture.py`, `ocr.py`, `text.py`
- Translation and its context: `translator.py`, `context.py`, `parallel.py`, `online.py`, `languages.py`, `models.py`
- Speech and dubbing: `audio.py`, `speech.py`, `dub.py`, `natural_voices.py`
- App, control panel and OBS overlay: `desktop.py`, `server.py`, `web/`
- Everything above is in `src/screen_translator/`. Installers are in `packaging/`.

## Rules

- **Privacy is the product.** Screen text stays on the computer unless the user picked the online model. The server listens on `127.0.0.1` only. Do not add another network request without the owner's approval.
- **`tests/acceptance/` holds settled decisions.** Read its `POLICY.md` before touching translation, pronoun or grouping code. Never edit a case just to make a change pass.
- Behaviour must match on Windows and macOS. If it cannot, say so in the README.
- A new model or dependency needs a licence that allows free redistribution.

## Commands

```bash
uv venv && uv pip install -e ".[desktop]" pytest pytest-asyncio
.venv/bin/python -m pytest          # Windows: .venv\Scripts\python -m pytest
```

`ST_E2E=1` adds slow tests that load a real model. GitHub runs them on Windows after every push to `main`.

## How work runs

- Read `docs/WORKBOARD.md` first and take the next approved item. Keep it current.
- Push straight to `main` once the tests pass here. No pull requests. Then read the Windows run, and fix or revert if it fails.
- Always finish, then commit and push, before ending a session. Never push half-done work.
- Pushing a `v*` tag builds installers, and one matching the version in `pyproject.toml` publishes a release. Only the owner tags.

## Skills

- `project-workflow-architect`: only when changing how this project works: this file, or project skills.
- `smart-orchestration`: before briefing workers, choosing effort, or picking who reviews.
- `ui-ux-pro-max`: before any work on a screen: readable text, contrast, spacing, touch and keyboard. A new look is the owner's choice. In a game it does not decide the art style.
- `orca-computer-use`: to try the real app window when no command can.

## Done when

The tests pass, a changed translation was compared before and after, someone other than the author reviewed it, and anything not checked is stated.
