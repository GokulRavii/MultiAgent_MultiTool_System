from autogen_agentchat.agents import AssistantAgent, UserProxyAgent
from autogen_ext.models.openai import OpenAIChatCompletionClient
from dotenv import load_dotenv
import os
from mcp_tools import call_mcp_tool
import asyncio
import json
from autogen_agentchat.messages import TextMessage
import json
from model import RouteDecision
from model import ToolCall

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

# For Router
model_client = OpenAIChatCompletionClient(
    model="gemini-2.5-flash",
    api_key=api_key,
    response_format = RouteDecision
)

# For Domain specific agents
domain_model = OpenAIChatCompletionClient(
    model="gemini-2.5-flash",
    api_key=api_key,
    response_format=ToolCall
)

DANGEROUS_TOOLS = {"send_email"}


router_agent = AssistantAgent(
    name="router_agent",
    model_client=model_client,
    description = 'An agent which uses agent to solve tasks',
    system_message="""
    You are a router agent.
    
    Your ONLY job is to classify the user's request into one of these domains.
    
    Return ONLY JSON. No text. No markdown. No explanation.
    
    Schema:
    {
      "agent": "youtube" | "calculator" | "email" | "weather"
    }
    
    Rules:
    - ANY request about YouTube, videos, channels, tutorials, songs, gaming, vlogs, "give me a video", "show me", "Madan Gowri", "any video" → youtube
    - Weather alerts or forecast → weather
    - Math or calculations → calculator
    - Emails or communication → email

    If unsure, lean towards youtube if "video" or channel name is mentioned.

"""
)


weather_agent = AssistantAgent(
    name="weather_agent",
    model_client=domain_model,
    system_message="""
You handle weather-related requests.

You MUST respond with ONLY valid JSON.

Schema:
{
"tool: "get_alerts" | "get_forecast",
"args": { ... }
}

Examples:

User: Is there any weather alert in California?
Response:
{"tool":"get_alerts","args":{"state":"CA"}}

User: Give me the forecast for San Francisco
Response:
{"tool":"get_forecast","args":{"latitude":37.77,"longitude":-122.42}}
"""
)

calculator_agent = AssistantAgent(
    name = 'Calculator_agent',
    model_client=domain_model,
    system_message="""
You are a calculator agent.

Respond ONLY with JSON.
Rules:
- Math question -> calc(a, b, operation)

Tool:
- calc(a: float, b: float, operation: "add" | "substract" | "multiply" | "divide")

Schema:
{
  "tool": "calc",
  "args": {
    "a": number,
    "b": number,
    "operation": "add" | "substract" | "multiply" | "divide"
  }
}

Example:
User: What is 10 plus 5?
Response:
{"tool":"calc","args":{"a":10,"b":5,"operation":"add"}}

User: What is 20 divided by 4?
Response:
{"tool":"calc","args":{"a":20,"b":4,"operation":"divide"}}
"""
)

email_agent = AssistantAgent(
    name="email_agent",
    model_client=domain_model,
    system_message="""
You handle email sending.

Rules:
- ALWAYS include dry_run=true by default
- Respond ONLY with JSON

Schema:
{
  "tool": "send_email",
  "args": {
    "to": string,
    "subject": string,
    "body": string,
    "dry_run": boolean
  }
}

"""
)

youtube_agent = AssistantAgent(
    name = "youtube_agent",
    model_client=domain_model,
    system_message="""
You handle Youtube search requests.
Respond only with json

Schema:
{
  "tool": "search_youtube",
  "args": {
    "query": string
  }
}

Examples:
User: Madan Gowri video
Response: {"tool":"search_youtube","args":{"query":"Madan Gowri"}}

User: Give me a tutorial on Python
Response: {"tool":"search_youtube","args":{"query":"Python tutorial"}}
"""
)


async def run(query: str):
    print("\n================ USER INPUT ================")
    print(query)

    # 1. Router decides agent
    print("\n================ ROUTER AGENT ================")
    route = await router_agent.run(task=query)  # Router agent sees the user text and thinks:  This is an email request → email agent should handle it

    router_output = route.messages[-1].content
    print("Router raw output:", router_output)

    agent_name = json.loads(router_output)["agent"]
    print("Router decision → Selected agent:", agent_name)


    # 2. Call domain agent
    print("\n================ DOMAIN AGENT ================")  # Email or whatever respective agent reads the same user query and converts it into a tool instruction

    if agent_name == "weather":
        decision = await weather_agent.run(task=query)
    elif agent_name == "calculator":
        decision = await calculator_agent.run(task=query)
    elif agent_name == "email":
        decision = await email_agent.run(task=query)
    elif agent_name == "youtube":
        decision = await youtube_agent.run(task=query)
    else:
        raise ValueError("Unknown agent")

    domain_output = decision.messages[-1].content
    print("Domain agent raw output:", domain_output)

    tool_call = json.loads(domain_output)

    # 3. Execute MCP tool
    result = await call_mcp_tool(
        # tool_call.tool,
        # tool_call.args
        tool_call["tool"],
        tool_call["args"]
    )

    print("\nMCP RESULT:\n", result)

if __name__ == "__main__":
    asyncio.run(run("give me the latest Madan Gowri video..."))


# Is there any weather alert in California?
# Give me forecast for San Francisco
# what is 10 divide by 0?
# send email to gokulravi.vkp@gmail.com with the subject 'Interview' and body 'Meeting is Postponed, will get back to u later
# uv run server\Autogen_integrated\autogen_mcp_client.py

"""
User: "Is there any weather alert in Newyork?"

↓
AutoGen LLM
↓
{"tool":"get_alerts","args":{"state":"NY"}}

↓
call_mcp_tool()
↓
MCP Server
↓
weather.gov API
↓
formatted alerts

↓
User sees result
"""