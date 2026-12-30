
import sys
import os
import site

# Forcefully inject all parent kernel python search paths so background uvicorn subprocesses can always resolve 'mcp'
for path in ['/usr/local/lib/python3.13/dist-packages', '/usr/lib/python3/dist-packages'] + site.getsitepackages():
    if path not in sys.path:
        sys.path.insert(0, path)

import yfinance as yf
from fastapi import FastAPI, Request
from mcp.server import Server
import mcp.types as types
from mcp.server.sse import SseServerTransport

# Initialize low-level Server for remote SSE
app = Server("FinancialRemoteServer")

@app.list_tools()
async def handle_list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="calculate_interest",
            description="Calculate simple interest.",
            inputSchema={
                "type": "object",
                "properties": {
                    "principal": {"type": "number", "description": "Principal amount"},
                    "rate": {"type": "number", "description": "Annual interest rate in percent"},
                    "time": {"type": "number", "description": "Time period in years"}
                },
                "required": ["principal", "rate", "time"]
            }
        ),
        types.Tool(
            name="fetch_stock_price",
            description="Fetch the latest closing price of a stock using yfinance.",
            inputSchema={
                "type": "object",
                "properties": {
                    "ticker": {"type": "string", "description": "Stock ticker symbol (e.g. AAPL, MSFT)"}
                },
                "required": ["ticker"]
            }
        ),
        types.Tool(
            name="fetch_historical_performance",
            description="Fetch historical stock closing prices and key statistics over a specified period using yfinance.",
            inputSchema={
                "type": "object",
                "properties": {
                    "ticker": {"type": "string", "description": "Stock ticker symbol (e.g. AAPL, MSFT)"},
                    "period": {"type": "string", "description": "Time period to fetch (e.g. 1mo, 3mo, 6mo, 1y)", "default": "3mo"}
                },
                "required": ["ticker"]
            }
        )
    ]

@app.call_tool()
async def handle_call_tool(
    name: str, arguments: dict | None
) -> list[types.TextContent]:
    if not arguments:
        return [types.TextContent(type="text", text="Error: No arguments provided.")]

    if name == "calculate_interest":
        try:
            principal = float(arguments.get("principal", 0))
            rate = float(arguments.get("rate", 0))
            time = float(arguments.get("time", 0))
            interest = (principal * rate * time) / 100.0
            total = principal + interest
            text = f"Principal: ${principal:.2f}, Rate: {rate}%, Time: {time} years\nSimple Interest: ${interest:.2f}\nTotal Amount: ${total:.2f}"
            return [types.TextContent(type="text", text=text)]
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error calculating interest: {str(e)}")]

    elif name == "fetch_stock_price":
        try:
            ticker = str(arguments.get("ticker", "")).strip()
            stock = yf.Ticker(ticker)
            hist = stock.history(period="1d")
            if hist.empty:
                return [types.TextContent(type="text", text=f"Could not find stock data for ticker '{ticker}'.")]
            latest_price = hist['Close'].iloc[-1]
            currency = stock.info.get('currency', 'USD')
            text = f"The latest closing price for {ticker.upper()} is {latest_price:.2f} {currency}."
            return [types.TextContent(type="text", text=text)]
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error fetching stock price for '{ticker}': {str(e)}")]

    elif name == "fetch_historical_performance":
        try:
            ticker = str(arguments.get("ticker", "")).strip().upper()
            period = str(arguments.get("period", "3mo")).strip()
            stock = yf.Ticker(ticker)
            hist = stock.history(period=period)
            if hist.empty:
                return [types.TextContent(type="text", text=f"Could not find historical data for ticker '{ticker}' with period '{period}'.")]

            start_price = hist['Close'].iloc[0]
            end_price = hist['Close'].iloc[-1]
            pct_change = ((end_price - start_price) / start_price) * 100.0
            high_price = hist['High'].max()
            low_price = hist['Low'].min()
            currency = stock.info.get('currency', 'USD')

            text = (f"Historical performance for {ticker} over {period}:\n"
                    f"Start Price: {start_price:.2f} {currency}\n"
                    f"End Price: {end_price:.2f} {currency}\n"
                    f"Performance Change: {pct_change:+.2f}%\n"
                    f"High Point: {high_price:.2f} {currency}\n"
                    f"Low Point: {low_price:.2f} {currency}")
            return [types.TextContent(type="text", text=text)]
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error fetching performance for '{ticker}': {str(e)}")]

    else:
        return [types.TextContent(type="text", text=f"Unknown tool: {name}")]

# Create FastAPI instance
web_app = FastAPI(title="Financial MCP Remote Server")
sse = SseServerTransport("/messages")

@web_app.get("/sse")
async def handle_sse(request: Request):
    from mcp.server.models import InitializationOptions
    # Use the protected ASGI callables _receive and _send from Starlette Request
    async with sse.connect_sse(
        request.scope,
        request._receive,
        request._send
    ) as (read_stream, write_stream):
        capabilities = types.ServerCapabilities(
            tools=types.ToolsCapability(listChanged=False)
        )
        await app.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="FinancialRemoteServer",
                server_version="1.0.0",
                capabilities=capabilities
            )
        )

@web_app.post("/messages")
async def handle_messages(request: Request):
    # Use the protected ASGI callables _receive and _send from Starlette Request
    await sse.handle_post_message(
        request.scope,
        request._receive,
        request._send
    )

if __name__ == '__main__':
    import uvicorn
    uvicorn.run("remote_server:web_app", host="127.0.0.1", port=8000)
