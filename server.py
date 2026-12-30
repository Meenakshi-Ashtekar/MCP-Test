
import sys
import json
import yfinance as yf
from mcp.server import Server
import mcp.types as types

# Initialize low-level Server
app = Server("FinancialServer")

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

    else:
        return [types.TextContent(type="text", text=f"Unknown tool: {name}")]

async def main():
    from mcp.server.stdio import start_stdio_server
    async with start_stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )

if __name__ == '__main__':
    import asyncio
    asyncio.run(main())
