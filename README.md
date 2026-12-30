server.py: Low-level MCP server using stdio transport (stdin/stdout/stderr pipes).

remote_server.py: Remote-hostable FastAPI server exposing MCP tools over HTTP SSE (/sse and /messages).

Why SSE over WebSockets: Standard HTTP/HTTPS compatibility with corporate firewalls/WAFs, native OAuth/JWT auth headers, and built-in reconnection.

HR AI Mapping: How the same read-only MCP tool pattern connects Claude and AskHR to Oracle HCM with RBAC, PII minimization, and audit logging.
