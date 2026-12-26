"""MCP 2.3.0, Python 3.12+: fictional public policy data, no model calls.

Run normally for in-process checks; use --stdio-check for a real subprocess
transport check, or --serve to run the server's stdio transport.
"""
import asyncio
import json
from pathlib import Path
import sys

from mcp import Client, StdioServerParameters
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel


class Policy(BaseModel):
    id: str
    version: str
    text: str


POLICIES = {
    "unopened": Policy(id="unopened", version="teaching-v1",
                       text="Unopened headphones may be returned within 30 days."),
    "opened": Policy(id="opened", version="teaching-v1",
                     text="Opened headphones require support review."),
}
server = MCPServer("Policy learning lab")


@server.tool()
def lookup_policy(policy_id: str) -> Policy:
    """Read a fictional policy by ID: unopened or opened. Does not issue returns."""
    if policy_id not in POLICIES:
        raise ToolError("Unknown policy ID")
    return POLICIES[policy_id].model_copy(deep=True)


@server.resource("policy://teaching/current")
def current_policies() -> str:
    """Read the complete fictional policy set used in this exercise."""
    return json.dumps([p.model_dump() for p in POLICIES.values()])


async def check(target) -> None:
    async with Client(target) as client:
        assert client.protocol_version == "2026-07-28"
        tools = await client.list_tools()
        assert [tool.name for tool in tools.tools] == ["lookup_policy"]
        result = await client.call_tool("lookup_policy", {"policy_id": "unopened"})
        assert not result.is_error
        policy = Policy.model_validate(result.structured_content)
        assert policy == POLICIES["unopened"]
        missing = await client.call_tool("lookup_policy", {"policy_id": "missing"})
        assert missing.is_error
        invalid = await client.call_tool("lookup_policy", {})
        assert invalid.is_error
        resource = await client.read_resource("policy://teaching/current")
        records = json.loads(resource.contents[0].text)
        assert {record["id"] for record in records} == {"opened", "unopened"}
        print("protocol:", client.protocol_version)
        print("policy:", policy.model_dump())
        print("checks: discovery, success, missing ID, missing argument, resource passed")


if __name__ == "__main__":
    if sys.argv[1:] == ["--serve"]:
        server.run(transport="stdio")
    elif sys.argv[1:] == ["--stdio-check"]:
        asyncio.run(check(StdioServerParameters(
            command=sys.executable,
            args=[str(Path(__file__).resolve()), "--serve"],
        )))
    elif not sys.argv[1:]:
        asyncio.run(check(server))
    else:
        raise SystemExit("Use no arguments, --stdio-check, or --serve")
