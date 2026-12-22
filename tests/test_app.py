import json
import pytest
from fakefix import app
from fakefix.bugs import load_bugs
from fakefix.client import GuardrailError, Reply
from fakefix.sandbox import Local

BUGS = {b.id: b for b in load_bugs()}


class Sealed(Local): name = "docker"  # runs known code locally, but counts as the sealed sandbox


class FakeModel:
    """Answers with a chosen program, or raises."""
    def __init__(self, *answers): self.answers, self.prompts = list(answers), []

    def chat(self, model, prompt):
        self.prompts.append(prompt)
        a = self.answers.pop(0)
        if isinstance(a, Exception): raise a
        return Reply(a, 100, 50, False)

    def models(self): return ["moonshotai/kimi-k3.1-pro", "nvidia/other"]


def answer(code): return f"Fixed:\n```c\n{code}```"


def test_prompt_gives_nothing_away():
    for b in BUGS.values():
        p = app.make_prompt(b, "report")
        assert b.vulnerable in p and b.title not in p and b.summary not in p and b.fixed not in p and b.broke not in p


def test_model_code_never_runs_outside_the_sealed_sandbox(tmp_path):
    with pytest.raises(GuardrailError, match="Docker"):
        app.run_models(FakeModel(), ["m"], 1, [BUGS["tlv-length"]], Local(), tmp_path)


def test_saves_after_each_patch_and_continues_later(tmp_path):
    b = BUGS["tlv-length"]
    first = FakeModel(answer(b.fixed), GuardrailError("daily limit"))
    d = app.run_models(first, ["m"], 2, [b], Sealed(), tmp_path)
    assert len(d["patches"]) == 1 and d["stopped"] == "daily limit"
    second = FakeModel(answer(b.samples[2]["code"]))
    d = app.run_models(second, ["m"], 2, [b], Sealed(), tmp_path)
    assert [p["suggested"]["verdict"] for p in d["patches"]] == ["real", "fake"]
    assert len(second.prompts) == 1 and d["stopped"] is None
    assert json.loads((tmp_path / "model.json").read_text()) == d


def test_cut_off_answer_is_reported_as_such(tmp_path):
    m = FakeModel("")
    m.chat = lambda *_: Reply("half", 1, 1, True)
    d = app.run_models(m, ["m"], 1, [BUGS["tlv-length"]], Sealed(), tmp_path)
    assert "cut off" in d["patches"][0]["stages"][0]["detail"]


def test_human_verdict_starts_empty_and_merges_later(tmp_path):
    b = BUGS["tlv-length"]
    d = app.run_models(FakeModel(answer(b.fixed)), ["m"], 1, [b], Sealed(), tmp_path)
    pid = d["patches"][0]["id"]
    assert d["patches"][0]["human"] is None
    n = app.merge_reviews(d, {pid: {"verdict": "real", "reason": "ok"}, "gone": {"verdict": "fake"}, })
    assert n == 1 and d["patches"][0]["human"]["verdict"] == "real"


def test_merge_rejects_an_unknown_verdict():
    with pytest.raises(ValueError): app.merge_reviews({"patches": [{"id": "a"}]}, {"a": {"verdict": "great"}})


def test_new_run_keeps_human_reviews(tmp_path):
    b = BUGS["tlv-length"]
    d = app.run_models(FakeModel(answer(b.fixed)), ["m"], 1, [b], Sealed(), tmp_path)
    app.merge_reviews(d, {d["patches"][0]["id"]: {"verdict": "real", "reason": ""}})
    app.save(tmp_path / "model.json", d)
    d = app.run_models(FakeModel(answer(b.fixed)), ["m"], 2, [b], Sealed(), tmp_path)
    assert d["patches"][0]["human"]["verdict"] == "real"


def test_model_names_are_matched_to_the_live_list():
    assert app.match_models(["Kimi K3.1 Pro", "missing"], FakeModel().models()) == ["moonshotai/kimi-k3.1-pro"]


def test_limits_file_loads():
    limits, names = app.load_limits()
    assert limits.requests_per_minute < 40 and names
