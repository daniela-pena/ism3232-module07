# database.py
# Author: Daniela Pena

import sqlite3


def query_all(db_file, sql, values=()):
    """Run a SELECT and return every row as a dictionary."""
    conn = sqlite3.connect(db_file)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(sql, values).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def query_one(db_file, sql, values=()):
    """Run a SELECT and return the first row as a dictionary, or None."""
    rows = query_all(db_file, sql, values)
    if rows == []:
        return None
    return rows[0]


def change(db_file, sql, values=()):
    """Run an INSERT or UPDATE, save it, and return the ID of the last row inserted."""
    conn = sqlite3.connect(db_file)
    cursor = conn.execute(sql, values)
    conn.commit()
    row_id = cursor.lastrowid
    conn.close()
    return row_id


def create_tables(db_file):
    """Create the tables and the sample rows, unless they are already there."""
    with open("schema.sql") as f:
        script = f.read()
    conn = sqlite3.connect(db_file)
    conn.executescript(script)
    conn.commit()
    conn.close()


def find_test(db_file, test_id):
    """Find a diagnostic test using its exact test ID."""
    return query_one(
        db_file, "SELECT * FROM diagnostic_tests WHERE test_id = ?", (test_id,)
    )


def find_test_by_name(db_file, test_name):
    """Find a diagnostic test using its exact name."""
    return query_one(
        db_file,
        "SELECT * FROM diagnostic_tests WHERE test_name = ? COLLATE NOCASE",
        (test_name,),
    )


def find_test_cost(db_file, test_id):
    """Find the cost information for a diagnostic test."""
    return query_one(db_file, "SELECT * FROM test_costs WHERE test_id = ?", (test_id,))


def all_tests(db_file):
    """Return all diagnostic tests and their cost information."""
    return query_all(
        db_file,
        """SELECT
            diagnostic_tests.*,
            test_costs.cash_price,
            test_costs.insured_estimate,
            test_costs.cost_note
        FROM diagnostic_tests
        LEFT JOIN test_costs
            ON diagnostic_tests.test_id = test_costs.test_id
        ORDER BY diagnostic_tests.test_id""",
    )


def add_change_request(db_file, test_id, field_name, proposed_value, reason):
    """Submit a proposed change to diagnostic test information."""
    allowed_fields = (
        "test_name",
        "category",
        "description",
        "preparation",
        "test_turnaround_time",
    )

    if field_name not in allowed_fields:
        raise ValueError("This field cannot be changed.")

    if find_test(db_file, test_id) is None:
        raise ValueError("Diagnostic test not found.")

    return change(
        db_file,
        """
        INSERT INTO change_requests
        (test_id, field_name, proposed_value, reason)
        VALUES (?, ?, ?, ?)
        """,
        (test_id, field_name, proposed_value, reason),
    )


def find_request(db_file, number):
    """Find one change request using its request number."""
    return query_one(
        db_file, "SELECT * FROM change_requests WHERE number = ?", (number,)
    )


def waiting_requests(db_file):
    """Return all change requests waiting for staff approval."""
    return query_all(
        db_file,
        "SELECT * FROM change_requests WHERE status = 'waiting' ORDER BY number",
    )


def approve_request(db_file, number, reviewed_by="Staff"):
    """Approve a request and apply the proposed change to the database."""
    request = find_request(db_file, number)

    if request is None:
        return f"Request {number} not found."

    if request["status"] == "approved":
        return f"Request {number} is already approved."

    if request["status"] == "rejected":
        return f"Request {number} was already rejected."

    allowed_fields = (
        "test_name",
        "category",
        "description",
        "preparation",
        "test_turnaround_time",
    )

    field_name = request["field_name"]

    if field_name not in allowed_fields:
        raise ValueError("This field cannot be changed.")

    conn = sqlite3.connect(db_file)

    conn.execute(
        f"UPDATE diagnostic_tests SET {field_name} = ? WHERE test_id = ?",
        (request["proposed_value"], request["test_id"]),
    )

    conn.execute(
        """
        UPDATE change_requests
        SET status = 'approved', reviewed_by = ?
        WHERE number = ?
        """,
        (reviewed_by, number),
    )

    conn.commit()
    conn.close()

    return f"Request {number} approved."


def reject_request(db_file, number, reviewed_by="Staff"):
    """Reject a request without changing the original diagnostic test."""
    request = find_request(db_file, number)

    if request is None:
        return f"Request {number} not found."

    if request["status"] == "approved":
        return f"Request {number} is already approved."

    if request["status"] == "rejected":
        return f"Request {number} is already rejected."

    change(
        db_file,
        """
        UPDATE change_requests
        SET status = 'rejected', reviewed_by = ?
        WHERE number = ?
        """,
        (reviewed_by, number),
    )

    return f"Request {number} rejected."


def turnaround_report(db_file):
    """Return the number of diagnostic tests for each turnaround time."""
    sql = """
        SELECT test_turnaround_time, COUNT(*) AS tests
        FROM diagnostic_tests
        GROUP BY test_turnaround_time
        ORDER BY test_turnaround_time
    """
    return query_all(db_file, sql)


def all_test_names(db_file):
    """Return the names of all diagnostic tests for a dropdown."""
    rows = query_all(
        db_file,
        "SELECT test_name FROM diagnostic_tests ORDER BY test_name",
    )
    return [row["test_name"] for row in rows]


def update_test_preparation(db_file, test_id, preparation):
    """Update the preparation instructions for one diagnostic test."""
    if find_test(db_file, test_id) is None:
        raise ValueError("Diagnostic test not found.")

    change(
        db_file,
        "UPDATE diagnostic_tests SET preparation = ? WHERE test_id = ?",
        (preparation, test_id),
    )


def reset_database(db_file):
    """Delete all three tables, then build them again from schema.sql."""
    conn = sqlite3.connect(db_file)
    conn.execute("DROP TABLE IF EXISTS change_requests")
    conn.execute("DROP TABLE IF EXISTS test_costs")
    conn.execute("DROP TABLE IF EXISTS diagnostic_tests")
    conn.commit()
    conn.close()
    create_tables(db_file)
