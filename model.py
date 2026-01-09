from pydantic import BaseModel
from typing import Literal

class RouteDecision(BaseModel):
    agent: Literal["weather", "calculator", "email"]

class ToolCall(BaseModel):
    tool: str
    args: dict