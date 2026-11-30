# keyword_model.py
# Author: Daniela Pena


class KeywordModel:
    """A stand-in model that decides with keyword rules. It needs no AI."""

    def decide(self, instructions, history, tools):
        """Return a reply or a tool request, based on the last message."""
        last = history[-1]

        if last["role"] == "tool":
            return {"text": last["content"]}

        text = last["content"].lower()

        if "cost" in text or "price" in text:
            return {
                "tool": "check_test_cost",
                "arguments": {"test_id": last["content"]},
            }

        if "test" in text:
            return {
                "tool": "look_up_test",
                "arguments": {"test_id": last["content"]},
            }

        if "hello" in text:
            return {"text": "Hello! Welcome to Bulls Baycare. How can I help you?"}

        return {
            "text": (
                "I'm not sure how to help with that. "
                "I can look up diagnostic tests or check their estimated costs."
            )
        }
