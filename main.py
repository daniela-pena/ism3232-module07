# main.py
# Author: Daniela Pena

from agent import SupportChatbot
from database import (
    all_tests,
    approve_request,
    create_tables,
    find_test,
    reject_request,
    waiting_requests,
)
from ollama_model import OllamaModel
from settings import DB_FILE, INSTRUCTIONS, MODEL_NAME
from tools import BullsBaycareTools

create_tables(DB_FILE)
bot = SupportChatbot(
    "Betsy",
    INSTRUCTIONS,
    BullsBaycareTools(DB_FILE),
    OllamaModel(MODEL_NAME),
)

print("Welcome to Bulls Baycare!")
print("I'm Betsy, your virtual assistant.")
print("Type a message, or type quit to stop.")

user_message = input("You: ").strip()

while user_message.lower() != "quit":
    reply = bot.respond(user_message)
    print(f"{bot.name}: {reply}")
    user_message = input("You: ").strip()

print(f"Messages in this conversation: {len(bot.history)}")

print("--- Staff Review ---")

requests = waiting_requests(DB_FILE)

if not requests:
    print("There are no pending change requests.")

for request in requests:
    number = request["number"]
    test = find_test(DB_FILE, request["test_id"])

    if test is not None:
        test_name = test["test_name"]
    else:
        test_name = f"Test {request['test_id']}"

    print(f"Request number: {number}")
    print(f"Diagnostic test: {test_name}")
    print(f"Field to change: {request['field_name']}")
    print(f"Proposed value: {request['proposed_value']}")
    print(f"Reason: {request['reason']}")

    answer = input("Approve or reject? (yes/no): ").strip().lower()

    if answer == "yes":
        print(approve_request(DB_FILE, number, "Staff"))
    elif answer == "no":
        print(reject_request(DB_FILE, number, "Staff"))
    else:
        print(f"Request {number} is still waiting.")

# Display all diagnostic tests after staff review.
print("--- Current Diagnostic Tests ---")

for test in all_tests(DB_FILE):
    print(
        f"{test['test_id']}: {test['test_name']} | "
        f"Cash price: ${test['cash_price']:.2f} | "
        f"Insured estimate: ${test['insured_estimate']:.2f}"
    )

print("Thank you for using Bulls Baycare!")
