"""Call the MCP server in-process, the way Claude would. Run: uv run python scripts/try_server.py"""

import asyncio
import json

from mcp import Client

from permit_copilot.core.salesforce import REPO_ROOT
from permit_copilot.server import mcp


async def main() -> None:
    async with Client(mcp) as client:
        tools = await client.list_tools()
        print("Tools:", [t.name for t in tools.tools])
        result = await client.call_tool("search_applications", {"min_age_days": 30})
        for row in result.structured_content["result"]:
            print(row)

        # The prompt-injection application, then a number that doesn't exist.
        truth = json.loads(
            (REPO_ROOT / "seed" / "ground_truth.json").read_text("utf-8")
        )
        injection = next(
            a["name"] for a in truth if a["scenario"] == "prompt_injection"
        )
        for number in (injection, "BLA-9999999999"):
            result = await client.call_tool(
                "get_application", {"application_number": number}
            )
            print(f"\nget_application {number} -> is_error={result.is_error}")
            if result.is_error:
                print(result.content[0].text)
            else:
                print(json.dumps(result.structured_content, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
