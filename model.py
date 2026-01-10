from pydantic import BaseModel
from typing import Literal

class RouteDecision(BaseModel):
    agent: Literal["weather", "calculator", "email", "youtube", "trip"]

class ToolCall(BaseModel):
    tool: str
    args: dict