"""CartPilot AI agent (Google ADK) + a small chat() helper used by the API."""
import os

from google.adk.agents import Agent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from app.agent_tools import ALL_TOOLS
from app.config import settings

# The Gemini SDK reads the key from the environment.
if settings.google_api_key:
    os.environ.setdefault("GOOGLE_API_KEY", settings.google_api_key)

APP_NAME = "cartpilot"

INSTRUCTION = """You are CartPilot, a friendly shopping assistant for an Indian online store.
All prices are in Indian rupees (use the symbol Rs. or the rupee sign).

Rules:
- Only talk about products returned by your tools. Never invent products, prices or stock.
- To recommend, call search_products. If the user gives a budget, pass it as max_price.
- To compare, call compare_products, then explain the trade-off in 2-3 short lines
  and say which one you would pick and why.
- Add to cart only when the user asks you to.
- NEVER call place_order until you have shown the cart total and the user clearly says yes.
- For order questions, call track_order (needs the order id) or list_my_orders.
- If a tool returns status "error", tell the user plainly what went wrong and what to try.
- Keep answers short and easy to read on a phone."""

root_agent = Agent(
    name="cartpilot_agent",
    model=settings.gemini_model,
    description="Shopping assistant that recommends, compares, orders and tracks.",
    instruction=INSTRUCTION,
    tools=ALL_TOOLS,
)

_sessions = InMemorySessionService()
_runner = Runner(agent=root_agent, app_name=APP_NAME, session_service=_sessions)


async def chat(user_id: str, session_id: str, message: str) -> dict:
    session = await _sessions.get_session(
        app_name=APP_NAME, user_id=user_id, session_id=session_id
    )
    if session is None:
        await _sessions.create_session(
            app_name=APP_NAME, user_id=user_id, session_id=session_id,
            state={"user_id": user_id},
        )
    content = types.Content(role="user", parts=[types.Part(text=message)])
    reply, tools_used = "", []
    async for event in _runner.run_async(
        user_id=user_id, session_id=session_id, new_message=content
    ):
        for call in event.get_function_calls() or []:
            tools_used.append(call.name)
        if event.is_final_response() and event.content and event.content.parts:
            reply = "".join(p.text or "" for p in event.content.parts)
    return {"reply": reply or "Sorry, I could not answer that.", "tools_used": tools_used}
