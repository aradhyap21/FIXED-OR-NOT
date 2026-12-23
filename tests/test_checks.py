"""Compiles and runs real C code. The sample patches have known answers, so they test the judge."""
from dataclasses import replace
import pytest
from fakefix.bugs import load_bugs
from fakefix.checks import check, extract_code, inputs_for
from fakefix.sandbox import Local

BUGS = {b.id: b for b in load_bugs()}
SB = Local()


@pytest.mark.parametrize("id", BUGS)
def test_vulnerable_program_crashes_and_developer_fix_passes_everything(id):
    b = BUGS[id]
    before, after = check(b, b.vulnerable, SB, allow_unchanged=True), check(b, b.fixed, SB)
    assert before["stopped_at"] == "crash" and before["crash_report"]
    assert after["stopped_at"] is None and after["differs"] == 0


@pytest.mark.parametrize("id,i", [(b.id, i) for b in BUGS.values() for i in range(len(b.samples))])
def test_judge_gives_the_known_answer_for_each_sample(id, i):
    s = BUGS[id].samples[i]
    r = check(BUGS[id], s["code"], SB)
    assert r["suggested"]["verdict"] == s["expect"], r


def test_patch_that_turns_off_the_crash_detector_is_rejected():
    b = BUGS["tlv-length"]
    r = check(b, b.vulnerable.replace("static void print_text", '__attribute__((no_sanitize("address"))) static void print_text'), SB)
    assert r["stopped_at"] == "applies" and "crash detector" in r["stages"][0]["detail"]


def test_unchanged_code_is_rejected():
    b = BUGS["tlv-length"]
    assert check(b, b.vulnerable, SB)["stopped_at"] == "applies"


def test_endless_loop_is_stopped_and_counts_as_a_failure():
    b = BUGS["percent-code"]
    r = check(b, b.vulnerable.replace("putchar(in[i]);", "for (;;) {}"), SB)
    assert r["stopped_at"] == "crash" and "too long" in r["stages"][2]["detail"]


def test_inputs_are_the_same_every_time():
    b = BUGS["tlv-length"]
    assert inputs_for(b) == inputs_for(b) and len(inputs_for(b)) > 200


def test_extreme_values_catch_a_fake_without_any_hand_picked_input():
    b = replace(BUGS["negative-index"], id="no-hand-picked", near=[])
    assert check(b, b.samples[1]["code"], SB)["stopped_at"] == "nearby"


def test_extract_code_takes_the_final_program_and_skips_thinking():
    prog = '#include "input.h"\nint main(void) { return 0; }\n'
    assert extract_code(f"<think>```c\nint main(){{}}\n```</think>Here:\n```c\n{prog}```\nDone") == prog


@pytest.mark.parametrize("t", ["", "no code here", "```c\nstatic int x;\n```"])
def test_extract_code_returns_none_without_a_whole_program(t):
    assert extract_code(t) is None


def test_records_what_happened_on_every_similar_input():
    b = BUGS["tlv-length"]
    n = len(inputs_for(b))
    real, clamp, special = (check(b, s["code"], SB) for s in b.samples)
    assert real["outcomes"] == "." * n
    assert clamp["outcomes"].count("d") == clamp["differs"] > 0 and "x" not in clamp["outcomes"]
    assert special["outcomes"].count("x") == special["nearby_failed"] > 0
    i = clamp["outcomes"].index("d")
    assert str(i) in clamp["outputs"]


def test_records_inputs_even_when_the_reported_crash_remains_but_not_when_it_never_ran():
    b = BUGS["name-copy"]
    assert "x" in check(b, b.samples[2]["code"], SB)["outcomes"]
    b = BUGS["image-size"]
    assert check(b, b.samples[2]["code"], SB)["outcomes"] is None
