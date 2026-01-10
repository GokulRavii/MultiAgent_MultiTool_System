from typing import Any
import httpx
from mcp.server.fastmcp import FastMCP
import sys

# Create an MCP server
mcp = FastMCP(
    name="weather",
    host="0.0.0.0",  # only used for SSE transport (localhost)
    port=8000,  # only used for SSE transport (set this to any port)
)

# Constants
NWS_API_BASE = "https://api.weather.gov"
USER_AGENT = "weather-app/1.0"


async def make_nws_request(url: str) -> dict[str, Any] | None:
    """Make a request to the NWS API with proper error handling."""
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/geo+json"
    }
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, headers=headers, timeout=30.0)
            response.raise_for_status()
            return response.json()
        except Exception:
            return None

def format_alert(feature: dict) -> str:
    """Format an alert feature into a readable string."""
    props = feature["properties"]
    return f"""
    Event: {props.get('event', 'Unknown')}
    Area: {props.get('areaDesc', 'Unknown')}
    Severity: {props.get('severity', 'Unknown')}
    Description: {props.get('description', 'No description available')}
    Instructions: {props.get('instruction', 'No specific instructions provided')}
    """

@mcp.tool()
async def get_alerts(state: str) -> str:
    """Get weather alerts for a US state.

    Args:
        state: Two-letter US state code (e.g. CA, NY)
    """
    url = f"{NWS_API_BASE}/alerts/active/area/{state}"
    data = await make_nws_request(url)

    if not data or "features" not in data:
        return "Unable to fetch alerts or no alerts found."

    if not data["features"]:
        return "No active alerts for this state."

    alerts = [format_alert(feature) for feature in data["features"]]
    return "\n---\n".join(alerts)

@mcp.tool()
async def get_forecast(latitude: float, longitude: float) -> str:
    """Get weather forecast for a location.

    Args:
        latitude: Latitude of the location
        longitude: Longitude of the location
    """
    # First get the forecast grid endpoint
    points_url = f"{NWS_API_BASE}/points/{latitude},{longitude}"
    points_data = await make_nws_request(points_url)

    if not points_data:
        return "Unable to fetch forecast data for this location."

    # Get the forecast URL from the points response
    forecast_url = points_data["properties"]["forecast"]
    forecast_data = await make_nws_request(forecast_url)

    if not forecast_data:
        return "Unable to fetch detailed forecast."

    # Format the periods into a readable forecast
    periods = forecast_data["properties"]["periods"]
    forecasts = []
    for period in periods[:5]:  # Only show next 5 periods
        forecast = f"""
                {period['name']}:
                Temperature: {period['temperature']}°{period['temperatureUnit']}
                Wind: {period['windSpeed']} {period['windDirection']}
                Forecast: {period['detailedForecast']}
                """
        forecasts.append(forecast)

    return "\n---\n".join(forecasts)

# Math Tool
from enum import Enum

class Operation(Enum):
    ADD = 'add'
    SUBSTRACT = "substract"
    MULTIPLY = "multiply"
    DIVIDE = "divide"

@mcp.tool()
async def calc(a:float, b:float, operation:Operation) -> float:
    """Perform basic arithmetic operations between two numbers.
    
    Args:
        a: First number
        b: Second number
        operation: The operation to perform"""
    
    if operation == Operation.ADD:
        return a+b
    elif operation == Operation.SUBSTRACT:
        return a-b
    elif operation == Operation.MULTIPLY:
        return a*b
    elif operation == Operation.DIVIDE:
        if b == 0:
            raise ValueError("cannot divide by 0")
        else:
            return a/b
    else:
        raise ValueError("Unknown operation")

# Email Tool
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from dotenv import load_dotenv
load_dotenv()

@mcp.tool()
async def send_email(to: str, subject: str, body: str, dry_run: bool = False) -> str:
    """
    Send an email.

    Args:
        to: Recipient email address
        subject: Email subject
        body: Email body text
        dry_run: If true, do not actually send
    """

    if dry_run:
        return f"""
            [DRY RUN]
            Email would be sent with:
            To: {to}
            Subject: {subject}
            Body:
            {body}
                
"""

    sender = os.getenv("EMAIL_USER")
    password = os.getenv("EMAIL_PASSWORD")
    host = os.getenv("EMAIL_HOST")
    port = int(os.getenv("EMAIL_PORT", 587))

    if not all([sender, password, host]):
        return "Email configuration is missing."

    try:
        msg = MIMEMultipart()
        msg["From"] = sender
        msg["To"] = to
        msg["Subject"] = subject

        msg.attach(MIMEText(body, "plain"))

        with smtplib.SMTP(host, port) as server:
            server.starttls()
            server.login(sender, password)
            server.send_message(msg)

        return f"Email successfully sent to {to}"

    except Exception as e:
        return f"Failed to send email: {str(e)}"


# Youtube tool
# import requests
# from bs4 import BeautifulSoup

# @mcp.tool()
# async def search_youtube(query: str) -> str:
#     """
#     Search Youtube and return top video link
#     """

#     search_url = f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}"
#     headers = {
#         "User-Agent": "Mozilla/5.0"
#     }

#     response = requests.get(search_url, headers=headers)
#     soup = BeautifulSoup(response.text, 'html.parser')

#     for link in soup.select("a"):
#         href = link.get("href")
#         if href and "/watch?v=" in href:
#             return f"https://www.youtube.com{href}"

#     return "No video found for your query."

@mcp.tool()
async def search_youtube(query: str) -> str:
    """
    Search YouTube and return a direct search link with good results.
    """
    safe_query = query.replace(" ", "+")
    search_url = f"https://www.youtube.com/results?search_query={safe_query}"
    
    return f"""
Here are the top YouTube results for "{query}":

{search_url}

Just click the link above — the first few videos are usually the best tutorials!
(Pro tip: Add '&sp=CAMSAhAB' to the URL for most relevant/recent results)
    """



@mcp.tool()
async def book_flight(
    from_city: str,
    to_city: str,
    date: str,
    passengers: int,

) -> str:
    """
    Book a flight ticket (mock booking).
    """

    return f"""
    Flight Booked Successfully!!

From: {from_city}
To: {to_city}
Date: {date}
Passengers: {passengers}


Booking ID: FLIGHT-{from_city[:2].upper()}{to_city[:2].upper()}12345
Status: CONFIRMED
"""

if __name__ == "__main__":
    if "--stdio" in sys.argv:
        mcp.run(transport="stdio")
    else:
        print("Running server with SSE transport")
        mcp.run(transport="sse")

    
# uv run server/mcpserver/server.py

# uv run mcp dev server/mcpserver/server.py For mcp inspector