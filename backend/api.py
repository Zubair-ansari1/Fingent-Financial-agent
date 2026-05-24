import asyncio

from agents import builder, checkpointer
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from pydantic import BaseModel

app = FastAPI(title="Fingent API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class chatMessage(BaseModel):
    message: str
    session_id: str

class deleteRequest(BaseModel):
    session_id: str

async def ai_streamer(message: str, session_id: str):

    CONFIG = {
        "configurable": {"thread_id": session_id},
        "metadata": {"thread_id": session_id},
    }

    async with AsyncSqliteSaver.from_conn_string("fingent.db") as checkpoint:
        agent = builder.compile(checkpointer=checkpoint)

        async for event in agent.astream_events(
            {"messages": [HumanMessage(content=message)]},
            config=CONFIG,
            version="v2"
        ):
            node_name = event["metadata"].get("langgraph_node")
            if node_name in ["sub1_node", "sub2_node", "sub3_node"]:
                if event["event"] == "on_chat_model_stream" and event["data"]["chunk"].content:
                    chunk = event["data"]["chunk"].content

                    yield chunk
                    await asyncio.sleep(0)



@app.post("/api/chat")
async def chat_endpoint(request: chatMessage):

    try:
        return StreamingResponse(
            ai_streamer(request.message, request.session_id), media_type="text/plain",
            headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
        )
    
    except Exception as e:
        print(f"chat endpoint error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to initiate chat stream: {str(e)}")

@app.post("/api/chat/delete")
async def delete_thread(request: deleteRequest):

    try:
        checkpointer.delete_thread(request.session_id)

        return {"status": "success", "session_id": request.session_id}
    except Exception as e:
        print(f"Delete Error: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete thread from DB")
