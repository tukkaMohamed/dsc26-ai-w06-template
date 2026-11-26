# AI usage

## Tools used, and for what

I used ChatGPT to help draft and review the offline runbook retrieval, asset and related-alert tools, MCP server wrappers, and the bounded triage loop. I ran the public tests locally and used their results to guide fixes.

## MCP version check

The task requires MCP Python SDK 2.2.0 (v2). The implementation imports `MCPServer` from `mcp.server` and registers tools with `@server.tool()`. It does not use the v1 `FastMCP` import.

## One additional hostile model move

A model could return a valid-looking note with duplicate citations or citations for runbooks it never retrieved. The loop filters citations against the IDs actually returned by `search_runbooks` during this run; unsupported citations are listed in `dropped_citations`, and if no valid citation remains the result is sent to human review.
