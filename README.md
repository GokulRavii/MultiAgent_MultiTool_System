# MCP Multi-Agent System

A production-grade multi-agent AI system using:

- AutoGen agents
- MCP tool server
- Router agent
- Domain agents (Weather, Calculator, Email)
- Real backend execution

## Features
- Multi-agent orchestration
- Tool execution via MCP
- Real email sending
- Weather API integration
- Calculator engine
- Safe dry-run mode

## Architecture

User → Router Agent → Domain Agent → MCP Server → Tool → Result

## Run

Start MCP server: uv run server_B.py

## ISSUES
In Trip agent it will expect all the arguments like from to and days.. right now if user didnt provide any one of these - error
In Fligh booking agents it will expect arguments like from to passenger date .. if user didnt provide any one of these  - error
