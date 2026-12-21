# Causeway

Hold the islands against the Hollow until the tide rises, in a turn-based
tactics crossing. **[Play it in the browser](https://sindri-games.github.io/causeway/)**
or on the [Sindri site](https://sindri.vardir.no/play/causeway/).

Three wardens hold small islands against the Hollow, who cross the causeway at
low tide, until the rising sea drowns them. Every Hollow shows what it will
strike before it strikes, so each turn is a puzzle with a visible answer.

Causeway is [Sindri](https://github.com/vardirhq/sindri-engine)'s showcase:
the place a finished engine capability proves it can be used in a game somebody
would choose to play. It is a lit low-poly diorama of imported models, so it
exercises the 3D renderer, model import, picking through a pointer ray, Weave
UI and Decay at once, natively and in the browser.

## What is where

- `assets/`: the game. The rules and the turn are Decay scripts, the screens
  Weave, the islands and figures GLB models, the sounds and score from the
  engine's Sound Lab.
- `tools/causeway_art.py` builds every island, figure and texture;
  `tools/level.py` writes the scene and prefabs from them. Both are generated
  output: change the scripts and re-run them, never the files.
- `src/` opens the project in the engine's player (`cargo run --bin sindri-causeway`), and
  `src/bin/causeway-capture.rs` photographs a crossing offscreen.
- `tests/` plays crossings headlessly through the same session.

## Development

It builds against the engine commit in `.sindri-engine`;
`python3 tools/pin_engine.py <commit>` moves the pin.

```sh
cargo run --bin sindri-causeway            # play it in a window
cargo test                                 # play crossings headlessly
python3 tools/causeway_art.py && python3 tools/level.py && python3 tools/check_causeway_art.py
cargo run --bin causeway-capture -- causeway.png
```

CI also runs the engine's `decay-lsp --check .` and `sindri project check .`,
exports the game, smokes it and turns the board in a real browser
(`tools/browser/causeway-rotation.mjs`), and deploys `main` to
https://sindri-games.github.io/causeway/.
