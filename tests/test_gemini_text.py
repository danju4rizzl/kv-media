"""One Gemini text model; a custom model falls back to it. Gemini is never called."""

from types import SimpleNamespace as NS

import pytest

from kv_media import gemini_text, review, titles
from kv_media.transcribe import Word

GOOD = '{"titles": [{"title": "A Real Title That Works", "style": "benefit"}]}'


class ApiError(Exception):
    def __init__(self, code, status=""):
        super().__init__(f"{code} {status}")
        self.code, self.status = code, status


def fake_client(monkeypatch, behaviour):
    """behaviour: model -> list of results per call (an exception or reply text)."""
    calls = []

    class Models:
        def generate_content(self, model, contents, config):
            calls.append(model)
            queue = behaviour.get(model) or [ApiError(404, "NOT_FOUND")]
            result = queue.pop(0) if len(queue) > 1 else queue[0]
            if isinstance(result, Exception):
                raise result
            return NS(text=result)

    class Client:
        def __init__(self, **_):
            self.models = Models()

    monkeypatch.setattr("google.genai.Client", Client)
    monkeypatch.setattr(gemini_text.time, "sleep", lambda s: None)
    return calls


WORDS = [Word(w, i, i + 0.5) for i, w in enumerate("one two three four five six".split())]


def test_chain_dedupes_and_strips_prefix():
    assert gemini_text.chain("models/a", ("b", "a", " c ")) == ["a", "b", "c"]


MODEL = gemini_text.DEFAULT_MODEL


def test_titles_and_review_use_the_one_model(monkeypatch):
    assert titles.model_name() == review.model_name() == MODEL == "gemini-3.1-flash-lite"
    calls = fake_client(monkeypatch, {MODEL: [GOOD]})
    assert titles.generate(WORDS, 60, True, "k").model == MODEL
    assert calls == [MODEL]


@pytest.mark.parametrize("problem", [ApiError(503, "UNAVAILABLE"), ApiError(404), "not json"])
def test_custom_model_falls_back_to_the_default(monkeypatch, capsys, problem):
    monkeypatch.setenv("GEMINI_TITLE_MODEL", "custom")
    calls = fake_client(monkeypatch, {"custom": [problem], MODEL: [GOOD]})
    pack = titles.generate(WORDS, 60, True, "k")
    assert pack.titles[0].text == "A Real Title That Works" and pack.model == MODEL
    assert calls == ["custom", MODEL]
    assert f"trying {MODEL}" in capsys.readouterr().out


def test_busy_waits_once_then_succeeds(monkeypatch, capsys):
    waits = []
    calls = fake_client(monkeypatch, {MODEL: [ApiError(503), GOOD]})
    monkeypatch.setattr(gemini_text.time, "sleep", waits.append)
    assert titles.generate(WORDS, 60, True, "k").model == MODEL
    assert waits == list(gemini_text.ROUND_DELAYS) and calls == [MODEL, MODEL]
    assert "Gemini is busy" in capsys.readouterr().out


def test_all_busy_gives_one_clear_error(monkeypatch):
    fake_client(monkeypatch, {MODEL: [ApiError(503, "UNAVAILABLE")]})
    with pytest.raises(titles.TitleError, match="every model failed.*503 UNAVAILABLE.*try again"):
        titles.generate(WORDS, 60, True, "k")


def test_other_errors_are_not_hidden(monkeypatch):
    fake_client(monkeypatch, {MODEL: [ApiError(401, "UNAUTHENTICATED")]})
    with pytest.raises(titles.TitleError, match="401"):
        titles.generate(WORDS, 60, True, "k")


def test_review_falls_back_too(monkeypatch):
    monkeypatch.setenv("GEMINI_REVIEW_MODEL", "custom")
    reply = '{"cuts": [{"line": 1, "remove": "two", "reason": "filler", "confidence": 0.9}]}'
    calls = fake_client(monkeypatch, {"custom": [ApiError(429, "RESOURCE_EXHAUSTED")], MODEL: [reply]})
    suggestions, cached = review.suggest(WORDS, 10, "k")
    assert [s.remove for s in suggestions] == ["two"] and not cached
    assert calls == ["custom", MODEL]
