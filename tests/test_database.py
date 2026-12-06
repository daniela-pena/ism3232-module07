import sqlite3

import pytest

from database import (
    add_change_request,
    all_test_names,
    approve_request,
    create_tables,
    find_request,
    find_test,
    reject_request,
    turnaround_report,
    update_test_preparation,
)


@pytest.fixture
def db_file(tmp_path):
    """Create a fresh temporary database for each test."""
    db_path = tmp_path / "test_bulls_baycare.db"
    create_tables(str(db_path))
    return str(db_path)


def test_create_tables_twice(db_file):
    """Creating tables twice should not duplicate sample records."""
    create_tables(db_file)
    create_tables(db_file)

    conn = sqlite3.connect(db_file)
    result = conn.execute("SELECT COUNT(*) FROM diagnostic_tests").fetchone()[0]
    conn.close()

    assert result == 5


def test_find_test_requires_exact_id(db_file):
    """Looking up a test should require its exact ID."""
    result = find_test(db_file, 1)

    assert result is not None
    assert result["test_id"] == 1

    result = find_test(db_file, 10)

    assert result is None


def test_find_test_prevents_sql_injection(db_file):
    """SQL entered as an ID should not execute."""
    malicious_id = "1 OR 1=1"

    result = find_test(db_file, malicious_id)

    assert result is None

    # Confirm the original database records still exist.
    conn = sqlite3.connect(db_file)
    count = conn.execute("SELECT COUNT(*) FROM diagnostic_tests").fetchone()[0]
    conn.close()

    assert count == 5


def test_add_change_request_gets_number_and_waiting_status(db_file):
    """A submitted request should receive a number and waiting status."""
    number = add_change_request(
        db_file,
        1,
        "preparation",
        "Fast for 12 hours.",
        "Updated preparation instructions.",
    )

    request = find_request(db_file, number)

    assert number > 0
    assert request is not None
    assert request["status"] == "waiting"
    assert request["test_id"] == 1


def test_approve_request_updates_test_once(db_file):
    """Approving a request should update the test exactly once."""
    number = add_change_request(
        db_file,
        1,
        "preparation",
        "Fast for 12 hours.",
        "Updated preparation instructions.",
    )

    result = approve_request(db_file, number, "Manager")

    assert result == f"Request {number} approved."

    test = find_test(db_file, 1)
    request = find_request(db_file, number)

    assert test["preparation"] == "Fast for 12 hours."
    assert request["status"] == "approved"
    assert request["reviewed_by"] == "Manager"

    # Approving it again should not apply the change again.
    second_result = approve_request(db_file, number, "Manager")

    assert second_result == f"Request {number} is already approved."

    test_after = find_test(db_file, 1)

    assert test_after["preparation"] == "Fast for 12 hours."


def test_reject_request_does_not_change_original_test(db_file):
    """Rejecting a request should preserve the original test information."""
    original_test = find_test(db_file, 1)
    original_preparation = original_test["preparation"]

    number = add_change_request(
        db_file, 1, "preparation", "No food for 24 hours.", "Proposed change."
    )

    result = reject_request(db_file, number, "Manager")

    assert result == f"Request {number} rejected."

    test_after = find_test(db_file, 1)
    request = find_request(db_file, number)

    assert test_after["preparation"] == original_preparation
    assert request["status"] == "rejected"

    # A rejected request should not be approved afterward.
    approval_result = approve_request(db_file, number, "Manager")

    assert approval_result == f"Request {number} was already rejected."

    test_final = find_test(db_file, 1)

    assert test_final["preparation"] == original_preparation


def test_turnaround_report_counts_tests(db_file):
    """The report should count tests grouped by turnaround time."""
    result = turnaround_report(db_file)

    assert result == [
        {
            "test_turnaround_time": "1-2 business days",
            "tests": 4,
        },
        {
            "test_turnaround_time": "2-3 business days",
            "tests": 1,
        },
    ]


def test_all_test_names_returns_all_names(db_file):
    """The function should return all diagnostic test names."""
    result = all_test_names(db_file)

    assert len(result) == 5
    assert "Complete Blood Count (CBC)" in result
    assert "Lipid Panel" in result


def test_update_test_preparation_changes_only_selected_test(db_file):
    """Updating preparation should not change other diagnostic tests."""
    original_test = find_test(db_file, 1)
    original_other_test = find_test(db_file, 2)

    update_test_preparation(
        db_file,
        1,
        "Fast for 12 hours before the test.",
    )

    updated_test = find_test(db_file, 1)
    unchanged_test = find_test(db_file, 2)

    assert updated_test["preparation"] == ("Fast for 12 hours before the test.")
    assert unchanged_test["preparation"] == (original_other_test["preparation"])

    # Updating a test ID that does not exist should raise an error.
    with pytest.raises(ValueError, match="Diagnostic test not found"):
        update_test_preparation(db_file, 10, "New instructions.")

    # Confirm the original test was actually changed.
    assert original_test["preparation"] != updated_test["preparation"]
