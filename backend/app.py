import os
import uuid

import markdown
from agents import get_all_threads, load_conversation
from flask import (
    Flask,
    redirect,
    render_template,
    url_for
)
from langchain_core.messages import AIMessage, HumanMessage

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
print(BASE_DIR)

template_dir = os.path.join(BASE_DIR, "..", "frontend", "templates")
static_dir = os.path.join(BASE_DIR, "..", "frontend", "static")

app = Flask(__name__, template_folder=template_dir, static_folder=static_dir)


@app.route("/")
def index():
    return redirect(url_for("fingent"))


@app.route("/fingent")
def fingent():
    all_sessions = get_all_threads()
    return render_template("chat.html", all_sessions=all_sessions)


@app.route("/newchat")
def new_chat():
    new_session = str(uuid.uuid4())
    return redirect(f"/chat/{new_session}")


@app.route("/chat/<session_id>")
def chat_session(session_id):

    messages = load_conversation(session_id)
    mssg_length = len(messages)

    temp_messages = []
    for msg in messages:
        if isinstance(msg, HumanMessage):
            role = "user"
            content = msg.content
        elif isinstance(msg, AIMessage) and msg.content:
            role = "ai"
            content = markdown.markdown(
                msg.content, extensions=["fenced_code", "tables"]
            )
        else:
            role = "tool"
            content = msg.content
        temp_messages.append({"role": role, "content": content})

    all_sessions = get_all_threads()
    return render_template(
        "chat.html",
        current_session=session_id,
        cur_sess_mssg_length=mssg_length,
        messages=temp_messages,
        all_sessions=all_sessions,
    )
