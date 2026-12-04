"""The two kinds of player.

* ``OllamaLLM``  the model under test, called through Ollama's local HTTP API
  (standard library only, no ``ollama`` package needed).
* ``StockfishOpponent``  the fixed opponent at a low level, via python-chess's
  UCI engine wrapper.

Both are small on purpose: the runner talks to them through two methods
(``generate`` and ``choose_move``), so tests can swap in fakes.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass


@dataclass
class Reply:
    text: str
    seconds: float
    eval_count: int | None = None
    error: str | None = None


class OllamaLLM:
    def __init__(self, model: str, host: str = "http://localhost:11434", timeout: float = 300.0):
        self.model = model
        self.host = host.rstrip("/")
        self.timeout = timeout

    def _post(self, path: str, payload: dict) -> dict:
        req = urllib.request.Request(
            self.host + path,
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read())

    def _get(self, path: str) -> dict:
        with urllib.request.urlopen(self.host + path, timeout=30) as resp:
            return json.loads(resp.read())

    def generate(self, system: str, prompt: str, options: dict, seed: int) -> Reply:
        payload = {
            "model": self.model,
            "system": system,
            "prompt": prompt,
            "stream": False,
            "options": {**options, "seed": seed},
        }
        start = time.perf_counter()
        try:
            data = self._post("/api/generate", payload)
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            return Reply(text="", seconds=time.perf_counter() - start, error=f"{type(exc).__name__}: {exc}")
        return Reply(
            text=data.get("response", ""),
            seconds=time.perf_counter() - start,
            eval_count=data.get("eval_count"),
        )

    def describe(self) -> dict:
        """Exact model identity for the manifest: tag, digest, Ollama version."""
        info: dict = {"model": self.model, "host": self.host}
        try:
            info["ollama_version"] = self._get("/api/version").get("version")
        except Exception as exc:  # noqa: BLE001 - record, don't crash the manifest
            info["ollama_version_error"] = str(exc)
        try:
            tags = self._get("/api/tags").get("models", [])
            match = next((m for m in tags if m.get("name") == self.model or m.get("model") == self.model), None)
            if match:
                info["digest"] = match.get("digest")
                info["details"] = match.get("details")
            else:
                info["digest_error"] = f"{self.model} not found in /api/tags; run `ollama pull {self.model}`"
        except Exception as exc:  # noqa: BLE001
            info["digest_error"] = str(exc)
        return info


class StockfishOpponent:
    def __init__(self, path: str, skill_level: int = 0, movetime: float = 0.05):
        import chess.engine

        self._chess_engine = chess.engine
        self.path = path
        self.skill_level = skill_level
        self.movetime = movetime
        self.engine = chess.engine.SimpleEngine.popen_uci(path)
        self.engine.configure({"Skill Level": skill_level})

    def choose_move(self, referee) -> str:
        result = self.engine.play(referee.board, self._chess_engine.Limit(time=self.movetime))
        return result.move.uci()

    def describe(self) -> dict:
        return {
            "engine": self.engine.id.get("name"),
            "path": self.path,
            "skill_level": self.skill_level,
            "movetime_s": self.movetime,
        }

    def close(self) -> None:
        self.engine.quit()
