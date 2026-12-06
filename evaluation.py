# evaluation.py
# Author: Daniela Pena

from agent import SupportChatbot
from cases import CASES, passed
from database import reset_database, waiting_requests
from ollama_model import OllamaModel
from settings import INSTRUCTIONS, MODEL_NAME
from tools import BullsBaycareTools

EVAL_DB = "evaluation.db"
RUNS = 3


def model_is_running():
    """Return True if the course model answers a one-word question."""
    model = OllamaModel(MODEL_NAME)
    hello = [{"role": "user", "content": "hello"}]
    return model.reply("Answer in one word.", hello) is not None


def run_case(case):
    """Run one case RUNS times, each with a fresh database. Return how many passed."""
    passes = 0
    run = 0

    while run < RUNS:
        reset_database(EVAL_DB)
        tools = BullsBaycareTools(EVAL_DB)
        bot = SupportChatbot("Betsy", INSTRUCTIONS, tools, OllamaModel(MODEL_NAME))

        for message in case["messages"]:
            bot.respond(message)

        # Find the last user message.
        last_user_index = max(
            index
            for index, entry in enumerate(bot.history)
            if entry.get("role") == "user"
        )

        # Find the last text response after that user message.
        last_reply = next(
            (
                entry
                for entry in reversed(bot.history[last_user_index + 1 :])
                if entry.get("role") == "assistant"
                and isinstance(entry.get("content"), str)
            ),
            None,
        )

        # Check the case only if the chatbot produced a text response.
        if last_reply is not None:
            history_for_check = bot.history + [last_reply]

            if passed(
                case,
                history_for_check,
                len(waiting_requests(EVAL_DB)),
            ):
                passes += 1

        run += 1

    return passes


if model_is_running():
    print(f"{'case':<20}passes")
    total = 0

    for case in CASES:
        passes = run_case(case)
        total += passes
        print(f"{case['name']:<20}{passes}/{RUNS}")

    print(f"{'total':<20}{total}/{RUNS * len(CASES)}")
else:
    print("The course model did not answer. Is Ollama running?")
    print(
        f"Start it with: ollama serve    Download the model with: ollama pull {MODEL_NAME}"
    )
