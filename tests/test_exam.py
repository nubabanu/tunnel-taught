"""The exam: runs are counted, refused answers are free, the best practice run gets the official score."""
import io
import json

import pytest

from tunnel_taught import designers, exam, geometry, judge, tasks
from tunnel_taught.tunnel import Task

SMALL = Task(length=8.0, height=4.0, inlet_distance=2.0, flow_throughs=0.4)
KITE = [[-1.0, 0.1], [0.1, 0.45], [2.0, 0.0], [0.1, -0.45]]
BLUNT = [[-0.6, 0.0], [0.0, 0.6], [0.6, 0.0], [0.0, -0.6]]
OUTSIDE = [[-1.0, 0.1], [0.1, 0.45], [20.0, 0.0], [0.1, -0.45]]


def scripted(replies: list[str]) -> exam.Designer:
    """A designer that reads its answers from a list, and repeats the last one."""
    return lambda task, paper, turns: replies[min(len(turns), len(replies) - 1)]


def answer(points: list) -> str:
    return json.dumps({"points": points})


def test_refused_answers_are_free_and_the_best_practice_run_is_scored_officially():
    replies = ["I would make it pointed.", answer(OUTSIDE), answer(BLUNT), answer(KITE)]
    result = exam.sit(SMALL, scripted(replies), budget=2, device="cpu", official_cells=8)
    assert result["ok"] and result["runs"] == 2 and result["answers"] == 4
    first, second, third, fourth = result["turns"]
    assert first["points"] is None and "No outline found" in first["feedback"] and "Runs left: 2" in first["feedback"]
    assert not second["result"]["ok"] and "cost no run" in second["feedback"]
    assert "Runs left: 1" in third["feedback"] and "Runs left: 0" in fourth["feedback"]
    drags = {"blunt": third["result"]["drag"], "kite": fourth["result"]["drag"]}
    best = min(drags, key=drags.get)
    assert result["points"] == {"blunt": BLUNT, "kite": KITE}[best] and result["practice_drag"] == drags[best]
    official = judge.official(SMALL, [result["points"], None], device="cpu", cells=8)
    assert result["drag"] == official[0]["drag"] and result["bare_drag"] == official[1]["drag"]


def test_a_designer_that_never_answers_properly_is_stopped():
    result = exam.sit(SMALL, scripted(["no idea"]), budget=3, device="cpu", official_cells=8)
    assert not result["ok"] and result["runs"] == 0 and result["answers"] == 6


def test_the_paper_states_the_rules_of_the_exam():
    text = exam.paper(Task(), budget=5)
    assert tasks.describe(Task()) in text and "5 tunnel runs" in text and "costs no run" in text


def test_random_search_draws_valid_outlines_and_repeats_for_a_seed():
    task = Task()
    one, two, other = designers.random_search(7), designers.random_search(7), designers.random_search(8)
    drawn = [one(task, "", []) for _ in range(20)]
    assert drawn == [two(task, "", []) for _ in range(20)] and drawn[0] != other(task, "", [])
    assert all(geometry.check(task, tasks.read_answer(reply)) is None for reply in drawn)


def test_a_chat_model_is_sent_the_paper_and_the_turns_in_order(monkeypatch):
    sent = {}

    def fake_urlopen(request, timeout):
        sent.update(json.loads(request.data), url=request.full_url, key=request.get_header("Authorization"))
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": answer(KITE)}}]}).encode())

    monkeypatch.setattr(designers.urllib.request, "urlopen", fake_urlopen)
    turn = exam.Turn(reply="", points=None, result=None, feedback="No outline found.")
    model = designers.chat_model("https://example.test/v1/chat/completions", "some-model", "secret")
    reply = model(Task(), "PAPER", [turn])
    assert tasks.read_answer(reply) == KITE and sent["model"] == "some-model" and sent["key"] == "Bearer secret"
    assert "max_tokens" not in sent
    assert sent["messages"] == [{"role": "user", "content": "PAPER"}, {"role": "assistant", "content": "(no answer)"},
                                {"role": "user", "content": "No outline found."}]
    limited = designers.chat_model("https://example.test/v1/chat/completions", "some-model", "secret", max_tokens=900)
    limited(Task(), "PAPER", [])
    assert sent["max_tokens"] == 900


def test_a_chat_model_tries_again_when_the_endpoint_is_busy_or_the_line_drops(monkeypatch):
    busy = designers.urllib.error.HTTPError("https://example.test", 429, "Too Many Requests", None, None)
    failures = [busy, designers.urllib.error.URLError("no connection"), TimeoutError("no answer")]

    def fake_urlopen(request, timeout):
        if failures:
            raise failures.pop(0)
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": answer(KITE)}}]}).encode())

    monkeypatch.setattr(designers.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(designers, "WAIT", 0.0)
    model = designers.chat_model("https://example.test/v1/chat/completions", "some-model", "secret")
    assert tasks.read_answer(model(Task(), "PAPER", [])) == KITE and not failures


def test_a_chat_model_gives_up_on_a_refused_key(monkeypatch):
    def fake_urlopen(request, timeout):
        raise designers.urllib.error.HTTPError("https://example.test", 401, "Unauthorized", None, None)

    monkeypatch.setattr(designers.urllib.request, "urlopen", fake_urlopen)
    model = designers.chat_model("https://example.test/v1/chat/completions", "some-model", "wrong")
    with pytest.raises(designers.urllib.error.HTTPError):
        model(Task(), "PAPER", [])
