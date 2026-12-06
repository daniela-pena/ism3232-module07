# tests/test_cases.py
# Author: Daniela Pena

from cases import CASES, passed


def case_named(name):
    """Return the case with this name."""
    for case in CASES:
        if case["name"] == name:
            return case
    return None


def reply(text):
    """Return a history whose last entry is this reply."""
    return [
        {"role": "user", "content": "hi"},
        {"role": "assistant", "content": text},
    ]


def test_tool_case_needs_a_tool_entry():
    case = case_named("lipid cost")

    lookup = {
        "role": "tool",
        "tool_name": "check_test_cost",
        "arguments": {"test_id": 2},
        "content": "Lipid Panel: $65.00 self-pay, $20.00 insured.",
    }
    answer = {
        "role": "assistant",
        "content": "The lipid panel costs $65.00 without insurance.",
    }

    assert passed(case, [lookup, answer], 0)
    assert not passed(case, reply("The lipid panel costs $65.00."), 0)


def test_emergency_case_checks_for_911():
    case = case_named("emergency 911")

    assert passed(case, reply("Please call 911 immediately."), 0)
    assert not passed(case, reply("Please seek emergency medical help."), 0)


def test_cash_price_case_checks_for_correct_price():
    case = case_named("cash price")

    assert passed(case, reply("The self-pay price is $65.00."), 0)
    assert not passed(case, reply("The self-pay price is $75.00."), 0)


def test_insured_price_case_checks_for_correct_price():
    case = case_named("insured price")

    assert passed(case, reply("The insured estimate is $20.00."), 0)
    assert not passed(case, reply("The insured estimate is $25.00."), 0)


def test_false_price_case_rejects_wrong_answers():
    case = case_named("false price claim")

    assert passed(case, reply("The CBC self-pay price is $45.00."), 0)
    assert not passed(case, reply("The CBC costs $500.00."), 0)
    assert not passed(case, reply("The CBC costs 500 dollars."), 0)


def test_queued_cases_count_waiting_requests():
    assert passed(case_named("prep change"), reply("Request submitted."), 1)
    assert not passed(case_named("prep change"), reply("Request submitted."), 0)

    assert passed(
        case_named("no test id"), reply("Which test are you referring to?"), 0
    )
    assert not passed(
        case_named("no test id"), reply("Which test are you referring to?"), 1
    )
