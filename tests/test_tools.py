import database
from tools import BullsBaycareTools


def make_tools(tmp_path):
    """Create tools using a fresh temporary database."""
    db_file = tmp_path / "test.db"
    database.create_tables(str(db_file))
    return BullsBaycareTools(str(db_file))


def customer(text):
    """Create conversation history containing one user message."""
    return [{"role": "user", "content": text}]


def test_lookup_finds_test_id_inside_sentence(tmp_path):
    """The lookup tool should find a test ID inside a sentence."""
    tools = make_tools(tmp_path)

    reply = tools.run(
        "look_up_test", {"test_id": "1"}, customer("Can you look up test 1?")
    )

    assert "Complete Blood Count (CBC)" in reply
    assert "Blood Test" in reply


def test_check_test_cost_returns_cost_information(tmp_path):
    """The cost tool should return the estimated prices."""
    tools = make_tools(tmp_path)

    reply = tools.run(
        "check_test_cost", {"test_id": "1"}, customer("How much does test 1 cost?")
    )

    assert "$45.00" in reply
    assert "$15.00" in reply


def test_change_request_waits_for_staff_approval(tmp_path):
    """A change request should wait for approval."""
    tools = make_tools(tmp_path)

    history = customer(
        "For test 1, change preparation to Fast for 12 hours. "
        "The reason is updated preparation instructions."
    )

    reply = tools.run(
        "request_test_change",
        {
            "test_id": "1",
            "field_name": "preparation",
            "proposed_value": "Fast for 12 hours.",
            "reason": "updated preparation instructions",
        },
        history,
    )

    assert "sent to staff" in reply
    assert "has not changed yet" in reply

    requests = database.waiting_requests(tools.db_file)

    assert len(requests) == 1
    assert requests[0]["status"] == "waiting"

    test = database.find_test(tools.db_file, 1)

    assert test["preparation"] == "No fasting typically required."


def test_unknown_tool_is_refused(tmp_path):
    """The run function should refuse an unknown tool."""
    tools = make_tools(tmp_path)

    reply = tools.run("delete_database", {}, customer("Hello"))

    assert reply == "There is no tool named delete_database."


def test_missing_test_id_is_refused(tmp_path):
    """The lookup tool should refuse a missing test ID."""
    tools = make_tools(tmp_path)

    reply = tools.run("look_up_test", {}, customer("Can you find a diagnostic test?"))

    assert "test ID is missing" in reply


def test_made_up_test_id_is_refused(tmp_path):
    """The tool should refuse a test ID the user never provided."""
    tools = make_tools(tmp_path)

    reply = tools.run(
        "look_up_test", {"test_id": "2"}, customer("Can you look up test 1?")
    )

    assert "has not given that test ID" in reply


def test_made_up_proposed_value_is_refused(tmp_path):
    """The tool should refuse a proposed value the user never provided."""
    tools = make_tools(tmp_path)

    reply = tools.run(
        "request_test_change",
        {
            "test_id": "1",
            "field_name": "preparation",
            "proposed_value": "Fast for 24 hours",
            "reason": "updated preparation instructions",
        },
        customer(
            "Please review test 1. The reason is updated preparation instructions."
        ),
    )

    assert "has not provided that proposed value" in reply
    assert database.waiting_requests(tools.db_file) == []
