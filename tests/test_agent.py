# test_agent.py
# Author: Daniela Pena

from agent import SupportChatbot
from fake_model import FakeModel
from keyword_model import KeywordModel
from tools import BullsBaycareTools


def test_agent_responds_to_greeting(tmp_path):
    """The chatbot should respond to a normal greeting."""
    tools = BullsBaycareTools(str(tmp_path / "test.db"))
    model = FakeModel(
        [{"text": "Hello! Welcome to Bulls Baycare. How can I help you?"}]
    )
    bot = SupportChatbot("Betsy", "You are Bulls Baycare's assistant.", tools, model)

    reply = bot.respond("Hello!")

    assert "Welcome to Bulls Baycare" in reply
    assert bot.count_user_messages() == 1


def test_agent_hands_off_sensitive_questions(tmp_path):
    """The chatbot should send sensitive questions to a human."""
    tools = BullsBaycareTools(str(tmp_path / "test.db"))
    model = FakeModel([{"text": "This should not be used."}])
    bot = SupportChatbot("Betsy", "You are Bulls Baycare's assistant.", tools, model)

    reply = bot.respond("I am having chest pain.")

    assert "human agent" in reply
    assert model.calls == 0


def test_agent_uses_keyword_model_for_greeting(tmp_path):
    """The keyword model should recognize a greeting."""
    tools = BullsBaycareTools(str(tmp_path / "test.db"))
    model = KeywordModel()
    bot = SupportChatbot("Betsy", "You are Bulls Baycare's assistant.", tools, model)

    reply = bot.respond("Hello!")

    assert "Welcome to Bulls Baycare" in reply


def test_agent_uses_tool_to_look_up_test(tmp_path):
    """The chatbot should use a tool when the model requests one."""
    import database

    db_file = str(tmp_path / "test.db")
    database.create_tables(db_file)

    tools = BullsBaycareTools(db_file)
    model = FakeModel(
        [
            {
                "tool": "look_up_test",
                "arguments": {"test_id": "1"},
            },
            {"text": "Here is the information about test 1."},
        ]
    )
    bot = SupportChatbot("Betsy", "You are Bulls Baycare's assistant.", tools, model)

    reply = bot.respond("Can you look up test 1?")

    assert "Here is the information about test 1." in reply
    assert model.calls == 2
    assert any(message["role"] == "tool" for message in bot.history)
