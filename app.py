import os
import streamlit as st
import yfinance as yf
from google import genai
from google.genai import types

st.set_page_config(page_title="MCP Financial Agent Demo", page_icon="📊", layout="centered")
st.title("📊 MCP Financial Agent Demo")
st.caption("Demonstrating structured tool-calling (Finance & Interest Calculator) — mirrored to the MCP architecture in `server.py` and `remote_server.py`.")

# --- Tool Definitions (matching your MCP server schemas) ---
def fetch_stock_price(ticker: str) -> str:
    """Fetch the latest stock price and basic info for a given ticker symbol."""
    try:
        stock = yf.Ticker(ticker.upper().strip())
        info = stock.info
        price = info.get("currentPrice") or info.get("regularMarketPrice")
        name = info.get("shortName", ticker.upper())
        if price is None:
            return f"Could not retrieve price for {ticker.upper()}."
        return f"{name} ({ticker.upper()}) is currently trading at ${price:,.2f}."
    except Exception as e:
        return f"Error fetching {ticker}: {e}"

def calculate_interest(principal: float, rate: float, years: int) -> str:
    """Calculate compound interest given principal ($), annual rate (%), and years."""
    amount = principal * ((1 + (rate / 100)) ** years)
    interest = amount - principal
    return f"After {years} years at {rate}% annual interest, ${principal:,.2f} grows to ${amount:,.2f} (Interest earned: ${interest:,.2f})."
    
def fetch_historical_performance(ticker: str, period: str = "3mo") -> str:
    """Fetch historical stock closing prices and key statistics over a specified period (e.g. 1mo, 3mo, 6mo, 1y)."""
    try:
        ticker = ticker.upper().strip()
        period = period.strip()
        stock = yf.Ticker(ticker)
        hist = stock.history(period=period)
        if hist.empty:
            return f"Could not find historical data for '{ticker}' over '{period}'."
        start_price = hist["Close"].iloc[0]
        end_price = hist["Close"].iloc[-1]
        pct_change = ((end_price - start_price) / start_price) * 100.0
        high_price = hist["High"].max()
        low_price = hist["Low"].min()
        currency = stock.info.get("currency", "USD")
        return (
            f"Historical performance for {ticker} over {period}:\n"
            f"Start Price: {start_price:.2f} {currency}\n"
            f"End Price: {end_price:.2f} {currency}\n"
            f"Performance Change: {pct_change:+.2f}%\n"
            f"High Point: {high_price:.2f} {currency}\n"
            f"Low Point: {low_price:.2f} {currency}"
        )
    except Exception as e:
        return f"Error fetching performance for '{ticker}': {e}"

# --- UI Tabs ---
tab1, tab2 = st.tabs(["🤖 AI Agent (Gemini)", "🔧 Direct Tool Tester"])

with tab1:
   
    st.markdown("Ask a natural-language question—Gemini will decide which tool to call.")
    prompt = st.text_input("Your question:", placeholder="e.g., What is the stock price of CHTR, and if I invest $10,000 at 6% for 5 years what do I get?")
    api_key = os.environ.get("GEMINI_API_KEY") or st.secrets.get("GEMINI_API_KEY", "")

    if st.button("Run Agent", type="primary") and prompt:
        if not api_key:
            st.error("GEMINI_API_KEY is not configured in Streamlit Secrets.")
        else:
            with st.spinner("Calling Gemini & executing tools..."):
                try:
                    client = genai.Client(api_key=api_key)
                    response = client.models.generate_content(
                        model="gemini-3.5-flash-lite",
                        contents=prompt,
                        config=types.GenerateContentConfig(
                             tools=[fetch_stock_price, calculate_interest, fetch_historical_performance],
                            temperature=0.2,
                        ),
                    )
                    st.success("Response")
                    st.write(response.text)
                except Exception as e:
                    st.error(f"Error: {e}")

with tab2:
    st.subheader("1. Stock Lookup Tool")
    ticker = st.text_input("Ticker Symbol", value="CHTR")
    if st.button("Get Price"):
        st.info(fetch_stock_price(ticker))

    st.divider()
    st.subheader("2. Compound Interest Tool")
    p = st.number_input("Principal ($)", value=10000.0, step=500.0)
    r = st.number_input("Annual Rate (%)", value=5.0, step=0.5)
    y = st.number_input("Years", value=5, step=1, min_value=1)
    if st.button("Calculate"):
        st.info(calculate_interest(p, r, int(y)))
