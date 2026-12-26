# Plan — 049

1. **Driver** `tests/live/axdriver.swift`: reads the accessibility tree of one PID, presses buttons, and drags files with real pointer events.
2. **Fake engine** `tests/live/fake_ollama.py`: the Ollama routes the app uses, with faults switched on over a control route.
3. **Runner** `tests/live/run_live.py`: starts the real debug app with its own home and the existing debug seam, runs checks named by SC-id, writes a result file.
4. **Real engine:** the bundled Ollama on a spare port with the pinned models, for rows about model output and real pulls.
5. **Updater:** a debug build with a config overlay (local endpoint, throwaway key), on a copy of the app.
6. **Port 11434:** last, in one short window, with Ollama.app stopped and then restored.
7. Fix bugs with a regression test, update the map, run all gates.

Constitution: no new outbound call. No app seam is added.
