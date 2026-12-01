"""Streamlit chat tab tests: the ticket must carry the real customer and Langfuse tracing.

The agent graph is replaced by a fake that records what it receives, so no LLM calls run.
"""

from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

import shopsmart.graph

APP = Path(__file__).resolve().parent.parent / "streamlit_app.py"


class FakeGraph:
    def __init__(self):
        self.calls = []

    def invoke(self, state, config):
        self.calls.append((state, config))
        return {
            "final_response": "ok",
            "category": "order_status",
            "priority": "low",
            "tools_used": [],
            "needs_escalation": False,
        }


@pytest.fixture
def fake_system(monkeypatch, data, known_names):
    graph, langfuse_handler = FakeGraph(), object()
    monkeypatch.setattr(
        shopsmart.graph,
        "build_system",
        lambda: (graph, None, None, data, known_names, langfuse_handler),
    )
    st.cache_resource.clear()
    yield graph, langfuse_handler
    st.cache_resource.clear()


def send_chat(text):
    at = AppTest.from_file(str(APP), default_timeout=30).run()
    at.sidebar.button[0].click().run()  # Initialize System
    at.chat_input[0].set_value(text).run()
    assert not at.exception
    return at


def test_chat_ticket_uses_customer_from_message(fake_system):
    graph, _ = fake_system
    send_chat("Hi, I'm Mary Thomas. My email is mary.thomas@email.com. Where is my order ORD-00073?")
    state, _ = graph.calls[-1]
    assert state["customer_id"] == "CUST-0010"
    assert state["customer_tier"] == "platinum"


def test_chat_ticket_from_unknown_sender_is_not_john_smith(fake_system):
    graph, _ = fake_system
    send_chat("Hi, I'm Pat Doe. My email is pat@example.com. Where is my order?")
    state, _ = graph.calls[-1]
    assert state["customer_id"] == "unknown"


def test_chat_ticket_is_traced_in_langfuse(fake_system):
    graph, langfuse_handler = fake_system
    send_chat("Hi, I'm James Taylor. My email is james.t@email.com. When will order ORD-00026 arrive?")
    _, config = graph.calls[-1]
    assert langfuse_handler in config.get("callbacks", [])
    assert config["configurable"]["thread_id"].startswith("thread-")
