"""Protocol-level tests: subprocess server, discovery and actual MCP tool calls."""
import unittest
import sys
import json
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def payload(result):
    if result.isError:
        raise AssertionError(str(result.content))
    return result.structuredContent or json.loads(result.content[0].text)


class MCPIntegrationTest(unittest.IsolatedAsyncioTestCase):
    async def test_complete_workflow(self):
        params = StdioServerParameters(command=sys.executable,
                                      args=[str(Path(__file__).with_name("server.py"))])
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = (await session.list_tools()).tools
                self.assertEqual({t.name for t in tools},
                                 {"get_funnel", "compare_segments", "propose_experiment"})
                self.assertTrue(all(t.annotations.readOnlyHint for t in tools))
                comparison = payload(await session.call_tool("compare_segments", {}))
                self.assertEqual([x["purchase_conversion_pct"] for x in comparison["segments"]],
                                 [7.0, 22.5, 40.0])
                for segment, conversion in [("new", 7.0), ("returning", 22.5), ("loyal", 40.0)]:
                    result = payload(await session.call_tool("get_funnel", {"segment": segment}))
                    self.assertEqual(result["purchase_conversion_pct"], conversion)
                    self.assertTrue(result["synthetic"])
                draft = payload(await session.call_tool("propose_experiment", {"segment": "new"}))
                self.assertEqual(draft["evidence"]["to"], "add_to_cart")
                self.assertEqual(draft["evidence"]["drop_off_pct"], 66.67)
                self.assertEqual(draft["status"], "DRAFT_ONLY")
                self.assertTrue(draft["requires_human_review"])
                rejected = await session.call_tool("get_funnel", {"segment": "unknown"})
                self.assertTrue(rejected.isError)


if __name__ == "__main__":
    unittest.main()
