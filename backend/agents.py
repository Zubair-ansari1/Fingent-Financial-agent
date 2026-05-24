import json
import os
import sqlite3
from typing import Annotated, TypedDict

from dotenv import load_dotenv
from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    SystemMessage,
)

from langchain_ollama import ChatOllama
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph, add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from tools import subgraph1_tools, subgraph2_tools, subgraph3_tools


load_dotenv()

os.environ["LANGSMITH_PROJECT"] = "Fingent"

class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    intent: str

llm = ChatOllama(model="gemma4:31b-cloud", reasoning=False)

# router node
async def router_node(state: AgentState):

    last_msg = state["messages"][-1]

    sys_msg = SystemMessage(
        content="You are expert in determining the intent of the user based on the user's query or question. "
        "Question or query can be related to financial analysis such as stock price, ETF data, historical data using ticker, searching of ticker if only company name is provided, ouput `stock_analysis`. "
        "Question can also be related to personal financial advice also, general conversation, questions related to MF, SIP, ETF, stocks, "
        "Investments, currency conversion, etc i.e. for information and guidance, output `personal_finance`. " 
        "Question can also be related to cryptocurrency and web3, such as live crypto price , crypto price history or global metadata, output `crypto_analysis`." \
        "You need to distinguish between the symbols or tickers for stocks and crypto properly and then output properly. Output must be strictly in structured format. Go through the question properly. "
        "\nINSTRUCTIONS:\n"
        "If a user asks question related to any one of above topics followed by asking news related to that specific topic then use that specific output. "
        "All three nodes have access to search news. If a user just asks news related to particular topic then output related to that topic only, as all three nodes have access to news. "
        "Output strictly in JSON object only. there are three outputs only, one is `stock_analysis` other is `personal_finance` and last is `crypto_analysis`"
        "for e.g {'intent': '<output>'}."
        "DON'T use markdown format, only pure JSON.\n\n"
        "User message:\n"
    )

    response = await llm.ainvoke([sys_msg, last_msg])
    response = response.content

    if not response:
        intent = "personal_finance"

    intent = json.loads(response)

    return {"intent": intent["intent"]}


# subgraph1
sub1_llm = llm.bind_tools(subgraph1_tools)
sub1_tools_node = ToolNode(subgraph1_tools)


async def sub1_node(state: AgentState):

    mssg = state["messages"][-12:]

    sys_msg = SystemMessage(
        content="You are an expert stock and market analyst. You have access to conversation history and various useful tools. "
        "Answer the user based ont the user's question, if required use necessary tools available to you and respond to the user. "
        "You have access to 6 external tools use that appropriately based on user's question. Include sources also received from tools response (Important). "
        "In certain conditions you have to use two tools for users question, for instance if user doesnt not know the ticker "
        "and only provide company's name you have to use ticker_lookup_with_name tool (only for stocks) you will get two results determine the exact one "
        "which matches user's question and then use other appropriate tool according to user's question. Answer the user's question "
        "properly. When retrieving news from tool mention the source also to the user after providing news. If you receive anyy error or no results from tools, tell the user about the error.\n"
        "\n\nconversation:\n"
    )

    try:
        response = await sub1_llm.ainvoke([sys_msg, *mssg])

        return {"messages": [response]}

    except Exception as e:
        print("Error:", e)

        return {"messages": [AIMessage(content=f"Error: {e}")]}


sub1 = StateGraph(AgentState)
sub1.add_node("sub1_node", sub1_node)
sub1.add_node("tools", sub1_tools_node)

sub1.add_edge(START, "sub1_node")
sub1.add_conditional_edges("sub1_node", tools_condition)
sub1.add_edge("tools", "sub1_node")

stock_analyst = sub1.compile(checkpointer=True)

# subgraph 2

sub2_llm = llm.bind_tools(subgraph2_tools)
sub2_tools_node = ToolNode(subgraph2_tools)


async def sub2_node(state: AgentState):

    mssg = state["messages"][-12:]

    sys_msg = SystemMessage(
        content="You are an expert Personal Finance Advisor and Portfolio Strategist. "
        "Your core focus is helping users understand wealth creation, budgeting, loans, "
        "retirement planning, and investment concepts like SIPs, Compound Interest, and Inflation. "
        "Answer user's general query or questions and engage in conversation if user is not talking about finance. "
        "\n\n"
        "CRITICAL RULES: "
        "1. NEVER attempt to perform complex mathematical calculations yourself. You MUST use the provided calculation tools for SIPs, Lumpsum, EMIs, and Inflation. "
        "2. When explaining a tool's result to the user, break down the numbers clearly (e.g., 'You invested X, you gained Y, your total is Z'). "
        "3. Do not provide specific stock-picking advice in this persona; focus on principles like diversification, asset allocation, and risk tolerance. "
        "4. Currency conversion tool is also available use it when needed."
        "5. Always present financial data in a structured, easy-to-read Markdown format."
        "\n\n"
        "Previous conversations:\n"
    )

    try:
        response = await sub2_llm.ainvoke([sys_msg, *mssg])

        return {"messages": [response]}

    except Exception as e:
        print("Personal finance node error:", e)

        return {"messages": [AIMessage(content=f"Error: {e}")]}


sub2 = StateGraph(AgentState)
sub2.add_node("sub2_node", sub2_node)
sub2.add_node("tools", sub2_tools_node)

sub2.add_edge(START, "sub2_node")
sub2.add_conditional_edges("sub2_node", tools_condition)
sub2.add_edge("tools", "sub2_node")

personal_agent = sub2.compile(checkpointer=True)

# subgraph 3 - crypto
sub3_llm = llm.bind_tools(subgraph3_tools)
sub3_tools_node = ToolNode(subgraph3_tools)


async def sub3_node(state: AgentState):

    mssg = state["messages"][-12:]

    sys_msg = SystemMessage(
        content="You are a cryptocurrency and web3 expert. Your core job is to answer questions related to "
        "cryptocurrencies and web3. You will be provided with the conversation history to understand the user query more better. "
        "You will be equipped with few tools for price fetching, price history or global crypto metadata. Use "
        "appropriate parameters for tool calling, once you received the response from tool, answer the user accordingly and include source of that price also. "
        "\n\n"
        "CRITICAL RULES: "
        "1. Use tools only when needed and include sources also which you will receive from tools response."
        "2. use appropriate parameters for example for live price use token ticker with usdt like BTCUSDT and for price history just use token symbol like BTC."
        "3. If a user provides the name of cryptocurrency instead of symbol or ticker and you don't know the symbol of the provided cryptocurrency or have any doubt then ask the user for proper symbol of that crypto."
        "\n\n"
        "Previous conversations:\n"
    )

    try:
        response = await sub3_llm.ainvoke([sys_msg, *mssg])

        return {"messages": [response]}

    except Exception as e:
        print("Crypto agent node error:", e)

        return {"messages": [AIMessage(content=f"Error: {e}")]}

sub3 = StateGraph(AgentState)
sub3.add_node("sub3_node", sub3_node)
sub3.add_node("tools", sub3_tools_node)

sub3.add_edge(START, "sub3_node")
sub3.add_conditional_edges("sub3_node", tools_condition)
sub3.add_edge("tools", "sub3_node")

crypto_agent = sub3.compile(checkpointer=True)


# main graph
conn = sqlite3.connect("fingent.db", check_same_thread=False)
checkpointer = SqliteSaver(conn=conn)

builder = StateGraph(AgentState)

builder.add_node("router_node", router_node)
builder.add_node("stock_analyst", stock_analyst)
builder.add_node("personal_agent", personal_agent)
builder.add_node("crypto_agent", crypto_agent)

builder.add_edge(START, "router_node")
builder.add_conditional_edges(
    "router_node",
    lambda state: state["intent"],
    {"stock_analysis": "stock_analyst", "personal_finance": "personal_agent", "crypto_analysis": "crypto_agent"},
)
builder.add_edge("stock_analyst", END)
builder.add_edge("personal_agent", END)
builder.add_edge("crypto_agent", END)

agent = builder.compile(checkpointer=checkpointer)



# sorts the conversations, and keeps the newest one at top or other sessions as top if interacted.
def get_all_threads():
    thread_timestamps = {}
    
    for checkpoint_tuple in checkpointer.list(None):
        thread_id = checkpoint_tuple.config["configurable"]["thread_id"]
        checkpoint = checkpoint_tuple.checkpoint
        
        # Extract the ISO timestamp ('ts') from the checkpoint
        ts = getattr(checkpoint, "ts", None) or checkpoint.get("ts", "")
        
        # Keep only the newest timestamp found for specific thread
        if thread_id not in thread_timestamps or ts > thread_timestamps[thread_id]:
            thread_timestamps[thread_id] = ts
            
    # Sort the thread IDs by their newest timestamp in reverse order (Newest -> Oldest)
    sorted_threads = sorted(
        thread_timestamps.keys(), 
        key=lambda thread: thread_timestamps[thread], 
        reverse=True
    )
    
    return sorted_threads

def load_conversation(thread_id):

    state = agent.get_state(config={"configurable": {"thread_id": thread_id}})

    return state.values.get("messages", [])
