from pydantic import BaseModel
from typing import Literal

class RouteDecision(BaseModel):
    agent: Literal["weather", "calculator", "email", "youtube"]

class ToolCall(BaseModel):
    tool: str
    args: dict