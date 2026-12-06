# app.py
# Author: Daniela Pena

import streamlit as st

from agent import SupportChatbot
from database import (
    all_test_names,
    all_tests,
    approve_request,
    create_tables,
    find_test_by_name,
    reject_request,
    turnaround_report,
    update_test_preparation,
    waiting_requests,
)
from fallback_model import FallbackModel
from keyword_model import KeywordModel
from ollama_model import OllamaModel
from settings import DB_FILE, INSTRUCTIONS, MODEL_NAME
from tools import BullsBaycareTools

# --------------------------------------------------
# The model switch and show()
# --------------------------------------------------

COURSE_MODEL = "Course model, keyword rules if it is down"
KEYWORDS_ONLY = "Keyword rules only (no AI)"


def make_model(choice):
    """Return the model selected in the sidebar."""
    if choice == KEYWORDS_ONLY:
        return KeywordModel()

    return FallbackModel(OllamaModel(MODEL_NAME), KeywordModel())


def show(text):
    """Display text while escaping dollar signs."""
    st.markdown(text.replace("$", "\\$"))


# --------------------------------------------------
# The sidebar
# --------------------------------------------------

create_tables(DB_FILE)

st.title("Bulls Baycare")

choice = st.sidebar.radio(
    "Model",
    [COURSE_MODEL, KEYWORDS_ONLY],
)

st.sidebar.caption(
    "If Ollama is not running, the keyword rules answer instead. "
    "They can look up tests and costs but cannot file change requests."
)


# --------------------------------------------------
# Create the chatbot once using session state
# --------------------------------------------------

if "bot" not in st.session_state:
    tools = BullsBaycareTools(DB_FILE)

    st.session_state.bot = SupportChatbot(
        "Betsy",
        INSTRUCTIONS,
        tools,
        KeywordModel(),
    )

bot = st.session_state.bot
bot.model = make_model(choice)


# --------------------------------------------------
# Create the tabs
# --------------------------------------------------

chat_tab, staff_tab = st.tabs(["Chat", "Staff"])


# --------------------------------------------------
# Chat tab
# --------------------------------------------------

with chat_tab:
    for message in bot.history:
        if message["role"] != "tool":
            with st.chat_message(message["role"]):
                show(message["content"])

    user_message = st.chat_input(
        "Ask Betsy about a diagnostic test, cost, or a change request"
    )

    if user_message:
        with st.spinner("Betsy is thinking..."):
            bot.respond(user_message)

        st.rerun()


# --------------------------------------------------
# Staff tab
# --------------------------------------------------

with staff_tab:
    # Show a success notice once.
    if "notice" in st.session_state:
        st.success(st.session_state.notice)
        del st.session_state.notice

    # ----------------------------------------------
    # Waiting change requests
    # ----------------------------------------------

    st.subheader("Waiting for approval")

    waiting = waiting_requests(DB_FILE)

    if waiting == []:
        st.write("Nothing is waiting.")

    for request in waiting:
        number = request["number"]

        text_col, approve_col, reject_col = st.columns([4, 1, 1])

        text_col.text(
            f"Request {number}: Test {request['test_id']}, "
            f"{request['field_name']} to {request['proposed_value']} "
            f"(Reason: {request['reason']})"
        )

        if approve_col.button("Approve", key=f"approve{number}"):
            st.session_state.notice = approve_request(DB_FILE, number)
            st.rerun()

        if reject_col.button("Reject", key=f"reject{number}"):
            st.session_state.notice = reject_request(DB_FILE, number)
            st.rerun()

    # ----------------------------------------------
    # Diagnostic test records
    # ----------------------------------------------

    st.subheader("Diagnostic Tests")

    st.dataframe(all_tests(DB_FILE))

    # ----------------------------------------------
    # Turnaround report
    # ----------------------------------------------

    st.subheader("Diagnostic Tests by Turnaround Time")

    st.dataframe(turnaround_report(DB_FILE))

    # ----------------------------------------------
    # Update preparation instructions
    # ----------------------------------------------

    st.subheader("Update Test Preparation Instructions")

    names = all_test_names(DB_FILE)

    if names:
        with st.form("update_preparation"):
            name = st.selectbox("Diagnostic Test", names)

            test = find_test_by_name(DB_FILE, name)

            if test is not None:
                preparation = st.text_area(
                    "New preparation instructions",
                    value=test["preparation"],
                )

                if st.form_submit_button("Save"):
                    update_test_preparation(
                        DB_FILE,
                        test["test_id"],
                        preparation,
                    )

                    st.session_state.notice = (
                        f"Preparation instructions for {name} were updated."
                    )

                    st.rerun()
    else:
        st.write("No diagnostic tests are available.")
