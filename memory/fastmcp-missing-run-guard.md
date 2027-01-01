---
gist: "Read when: an MCP client cannot connect to a FastMCP server in this repository family, or the server exits immediately with no error."
---

# Diagnose an immediate stdio exit

- 2027-01-01 - Since the SDK v2 migration (`9e2871d`), [server.py](../server.py)
  creates an `MCPServer`. Its main guard calls `mcp.run()` for stdio.
  Check the client interpreter and script path against the checkout.
  Run [the stdio test](../tests/test_stdio.py) from the checkout root with
  that interpreter, using `python -m unittest discover -s tests -p test_stdio.py`.
  It starts the script from a temporary directory, initializes a session,
  lists the tools and converts documents.
- 2026-05-18 - In the earlier FastMCP server, registering tools without
  calling `mcp.run()` let the process exit silently. Commit `759163a`
  restored the entry point.
