# tools.py
# Author: Daniela Pena

import database

IGNORED_WORDS = {
    "a",
    "an",
    "the",
    "is",
    "to",
    "for",
    "of",
    "and",
    "that",
    "because",
    "my",
    "i",
    "am",
    "reason",
    "request",
    "requested",
    "change",
    "update",
}


class BullsBaycareTools:
    """The tools Betsy can use to access the Bulls Baycare database."""

    def __init__(self, db_file):
        """Remember which database the tools will use."""
        self.db_file = db_file

    def tool_list(self):
        """Return the tools Betsy is allowed to use."""
        return [
            self.look_up_test,
            self.check_test_cost,
            self.request_test_change,
            self.check_request,
        ]

    def look_up_test(self, test_id):
        """Look up information about one diagnostic test.

        Args:
            test_id: The ID of the diagnostic test, like 1.
        """
        for word in test_id.split():
            try:
                number = int(word.strip("?.!,#"))
            except ValueError:
                continue

            test = database.find_test(self.db_file, number)

            if test is not None:
                return (
                    f"{test['test_name']} is in the {test['category']} category. "
                    f"{test['description']} "
                    f"Preparation: {test['preparation']} "
                    f"Turnaround time: {test['test_turnaround_time']}."
                )

        return "No diagnostic test with that ID was found."

    def check_test_cost(self, test_id):
        """Look up the estimated cost of a diagnostic test.

        Args:
            test_id: The ID of the diagnostic test, like 1.
        """
        for word in test_id.split():
            try:
                number = int(word.strip("?.!,#"))
            except ValueError:
                continue

            test = database.find_test(self.db_file, number)

            if test is not None:
                cost = database.find_test_cost(self.db_file, number)

                if cost is None:
                    return "Cost information for this test was not found."

                return (
                    f"The estimated cash price for {test['test_name']} "
                    f"is ${cost['cash_price']:.2f}. "
                    f"The estimated insured amount is "
                    f"${cost['insured_estimate']:.2f}. "
                    f"{cost['cost_note']}"
                )

        return "No diagnostic test with that ID was found."

    def request_test_change(self, test_id, field_name, proposed_value, reason):
        """Submit a proposed change to diagnostic test information.

        Staff must approve the request before the database is changed.

        Args:
            test_id: The diagnostic test ID, like 1.
            field_name: The field that should be changed.
            proposed_value: The new information being proposed.
            reason: The reason for the requested change.
        """
        try:
            number = int(test_id)
        except ValueError:
            return "Test IDs must be numbers, like 1."

        if database.find_test(self.db_file, number) is None:
            return "No diagnostic test with that ID was found."

        try:
            request_number = database.add_change_request(
                self.db_file, number, field_name, proposed_value, reason
            )
        except ValueError as error:
            return str(error)

        return (
            f"Change request {request_number} was sent to staff. "
            "The diagnostic test has not changed yet."
        )

    def check_request(self, number):
        """Check the status of a submitted change request.

        Args:
            number: The change request number, like 1.
        """
        try:
            request_number = int(number)
        except ValueError:
            return "Request numbers must be numbers, like 1."

        request = database.find_request(self.db_file, request_number)

        if request is None:
            return f"There is no request {number}."

        test = database.find_test(self.db_file, request["test_id"])

        if test is None:
            test_name = f"test {request['test_id']}"
        else:
            test_name = test["test_name"]

        if request["status"] == "waiting":
            return f"Request {request_number} for {test_name} is waiting for staff."

        return f"Request {request_number} for {test_name} was {request['status']}."

    def run(self, name, arguments, history):
        """Check a tool request before allowing it to run."""

        if name == "look_up_test":
            test_id = self.clean(arguments, "test_id")

            if test_id == "":
                return "The test ID is missing. Ask the user for it."

            if not self.customer_said(history, test_id):
                return "The user has not given that test ID. Ask them for it."

            return self.look_up_test(test_id)

        if name == "check_test_cost":
            test_id = self.clean(arguments, "test_id")

            if test_id == "":
                return "The test ID is missing. Ask the user for it."

            if not self.customer_said(history, test_id):
                return "The user has not given that test ID. Ask them for it."

            return self.check_test_cost(test_id)

        if name == "request_test_change":
            test_id = self.clean(arguments, "test_id")
            field_name = self.clean(arguments, "field_name")
            proposed_value = self.clean(arguments, "proposed_value")
            reason = self.clean(arguments, "reason")

            if test_id == "" or proposed_value == "" or reason == "":
                return "The test ID, proposed value, and reason are all required."

            if not self.customer_said(history, test_id):
                return "The user has not given that test ID. Ask them for it."

            if not self.customer_said(history, proposed_value):
                return "The user has not provided that proposed value. Ask them for it."

            if not self.customer_said(history, reason, threshold=0.40):
                return "The user has not provided that reason. Ask them for it."

            return self.request_test_change(test_id, field_name, proposed_value, reason)

        if name == "check_request":
            number = self.clean(arguments, "number")

            if number == "":
                return "The request number is missing. Ask the user for it."

            if not self.customer_said(history, number):
                return "The user has not given that request number. Ask them for it."

            return self.check_request(number)

        return f"There is no tool named {name}."

    def clean(self, arguments, key):
        """Return one argument as text without extra spaces."""
        return str(arguments.get(key, "")).strip()

    def words(self, text):
        """Return lowercase text as whole words without surrounding punctuation."""
        cleaned = []

        for word in text.lower().split():
            cleaned.append(word.strip("?.!,#"))

        return " " + " ".join(cleaned) + " "

    def customer_said(self, history, text, threshold=0.80):
        """Check whether the user provided the important words in a value."""
        wanted = set(self.words(text).split()) - IGNORED_WORDS

        if not wanted:
            return False

        user_messages = " ".join(
            message["content"] for message in history if message["role"] == "user"
        )

        provided = set(self.words(user_messages).split()) - IGNORED_WORDS
        matches = wanted.intersection(provided)

        return len(matches) / len(wanted) >= threshold
