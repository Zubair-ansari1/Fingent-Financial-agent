import os
import requests
from typing import Literal, Optional

import pandas as pd
import yfinance as yf
from dotenv import load_dotenv
from langchain_core.tools import tool
from tavily import TavilyClient

load_dotenv()

# subgraph1 tools

client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))


@tool
def get_stock_price(ticker: str):
    """A tool to get a stock price of a company using a ticker. Input is a ticker/symbol like 'MSFT' output is price analysis."""

    try:
        data = yf.Ticker(ticker)
        return f"analyst_price_targets: {data.analyst_price_targets} \nmarket_cap: ${data.info['marketCap']} \nSource: Yahoo Finance."
    except Exception as e:
        return f"Error: {e}"


@tool
def get_multiple_stocks_price(tickers: str):
    """A tool to get stock price for multiple stocks at once. Input is multiple tickers separated by spaces like 'MSFT AAPL NVDA'. Output their prices and analysis"""

    try:
        if len(tickers.split()) > 3:
            return "Maximum 3 tickers allowed only."

        data = yf.Tickers(tickers)
        response = {}
        for ticker in tickers.split():
            response[ticker] = data.tickers[ticker].analyst_price_targets

        return {
            "data": {
            tickers.split()[0]: response[tickers.split()[0]],
            tickers.split()[1]: response[tickers.split()[1]],
            tickers.split()[2]: response[tickers.split()[2]],
            },
            "source": "Yahoo Finance"
        }
    except Exception as e:
        return f"Error: {e}"


@tool
def get_history(
    ticker: str,
    period: Literal[
        "1d", "5d", "1mo", "3mo", "6mo", "1y", "2y", "5y", "10y", "ytd", "max"
    ],
):
    """A tool to get stock history by period. Input is a ticker like 'MSFT' and period like '1mo' for getting history data of a stock."""

    try:
        data = yf.Ticker(ticker).history(period=period)
        data = data.reset_index()
        pd.to_datetime(data["Date"])
        data["Date"] = data["Date"].dt.date

        history = {}

        for index, row in data.iterrows():
            history[str(row["Date"])] = {
                "open": round(row["Open"], 3),
                "high": round(row["High"], 3),
                "low": round(row["Low"], 3),
                "close": round(row["Close"], 3),
            }

        return {f"history_of_{ticker}": history, "Source": "Yahoo Finance"}
    except Exception as e:
        return f"Error: {e}"


@tool
def get_etf_data(ticker: str):
    """A tool to get ETF data by ticker. Input is a single ticker symbol like 'SPY' and output is data related to the ETF such as description, top holders,etc."""
    try:
        data = yf.Ticker(ticker).funds_data

        return {
            "description": data.description,
            "top_holdings": data.top_holdings,
            "fund_overview": data.fund_overview,
            "bond_ratings": data.bond_ratings,
            "Source": "Yahoo Finance"
        }
    except Exception as e:
        return f"Error: {e}"


@tool
def ticker_lookup_with_name(company_name: str):
    """A tool to search symbol using company name. Input is company name (string). Outputs top 2 results for the search which can include details such as symbol/ticker, type, name, etc"""
    try:
        info = {}
        stock = yf.Lookup(company_name).get_stock(count=2)
        stock = stock.reset_index()
        for index, row in stock.iterrows():
            info[index] = {
                "name": row["shortName"],
                "symbol": row["symbol"],
                "exchange": row["exchange"],
            }

        return info
    except Exception as e:
        return f"Error: {e}"


@tool
def get_finance_news(user_query: str):
    """A web search tool for searching latest news about finance, stocks ,etc. Input is a query string."""
    try:
        response = client.search(
            query=user_query,
            include_answer=True,
            topic="finance",
            search_depth="advanced",
            max_results=5,
            time_range="day",
        )

        return response
    except Exception as e:
        return f"Error: {e}"


subgraph1_tools = [
    get_stock_price,
    get_multiple_stocks_price,
    get_history,
    get_etf_data,
    ticker_lookup_with_name,
    get_finance_news,
]

# =================================================================================
# subgraph2 tools

@tool
def convert_currency(base_currency: str, to_currency: str, amount: str):
    """This function converts one currency into other currency. Parameters are base_currency (FROM), to_currency (TO) and amount.
    base and to currencies are symbols such as INR, EUR, GBP, USD, AUD, CAD, PEN, etc."""

    try:
        response = requests.get(f"https://v6.exchangerate-api.com/v6/c7949b3c5a240485190e483d/pair/{base_currency}/{to_currency}/{amount}")

        return {
            "data": response.json(),
            "source": "https://exchangerate-api.com",
        }
    
    except Exception as e:
        return f"currency conversion error: {e}"


@tool
def calculate_loan_emi(principal_amount: float, annual_interest_rate: float, tenure_years: int) -> dict:
    """
    Calculates the Equated Monthly Installment (EMI) for a loan (e.g., Home Loan, Car Loan).
    Use this when the user asks how much their monthly payment will be for a specific loan amount.
    """
    monthly_rate = (annual_interest_rate / 100) / 12
    months = tenure_years * 12
    
    # EMI Formula: P * r * (1 + r)^n / ((1 + r)^n - 1)
    emi = principal_amount * monthly_rate * ((1 + monthly_rate)**months) / (((1 + monthly_rate)**months) - 1)
    total_payment = emi * months
    total_interest = total_payment - principal_amount
    
    return {
        "monthly_emi": round(emi, 2),
        "total_interest_payable": round(total_interest, 2),
        "total_payment": round(total_payment, 2)
    }

@tool
def calculate_sip_future_value(monthly_investment: float, annual_return_rate: float, years: int) -> dict:
    """
    Calculates the future value of a Systematic Investment Plan (SIP).
    Use this when the user asks about investing a fixed amount every month over a period of time.
    """
    months = years * 12
    monthly_rate = (annual_return_rate / 100) / 12
    
    # SIP Future Value Formula: P * [((1 + r)^n - 1) / r] * (1 + r)
    future_value = monthly_investment * (((1 + monthly_rate)**months - 1) / monthly_rate) * (1 + monthly_rate)
    total_invested = monthly_investment * months
    wealth_gained = future_value - total_invested
    
    return {
        "total_invested": round(total_invested, 2),
        "estimated_returns": round(wealth_gained, 2),
        "future_value": round(future_value, 2)
    }

subgraph2_tools = [
    convert_currency,
    calculate_loan_emi,
    calculate_sip_future_value,
    get_finance_news
]

# ====================================================
# subgraph3 tools - crypto


@tool
def live_crypto_price(symbol: str):
    """Fethches live prize of the crypto from binance api. Input is an ticker like `BTCUSDT`"""

    try:
        price = requests.get(f"https://api.binance.com/api/v3/ticker/price?symbol={symbol}")

        return {
            "price": price.json(),
            "source": "binance.com"
        }

    except Exception as e:
        return f"Error Fetching in price: {e}"

@tool
def get_crypto_properties(symbol: str, include: Optional[str]):
    """Use this function to get properties of a single cryptocurrency, such as market cap, last price, volume, and optional data 
    with include parameter with values such as `ath, analysis, socials, ico, ranges, news, platforms, categories, and exchanges."""

    try:
        response = requests.get(f"https://coincodex.com/api/v1/assets/get_asset?symbol={symbol}&include={include}")

        return response.json()

    except Exception as e:
        return f"Error in getting crypto properties: {e}"

@tool
def crypto_price_history(symbol: str, duration: Literal["1H", "1D", "7D", "1M", "3M", "6M", "YTD", "1Y", "3Y", "5Y", "ALL", "ATH"]):
    """Fetches historical price based on duration. Input is symbol like 'BTC' and duration like '1D - one day, 1M - one month'."""

    try:
        history = requests.get(f"https://coincodex.com/api/v1/assets/get_charts?assets={symbol}&charts={duration}&samples=xs")

        history = history.json()[symbol][duration]

        new_history = []
        import datetime
        for hist in history:

            dt_object = datetime.datetime.fromtimestamp(hist[0], tz=datetime.timezone.utc)
            # dt_object.strftime("%d-%m-%Y %H-%M-%S"), hist[1])
            new_history.append([dt_object.strftime("%d-%m-%Y %H-%M"), hist[1]])

        return {
            "history": new_history,
            "source": "coincodex.com"
        }

    except Exception as e:
        return f"Error fetching price history: {e}"
    
@tool
def global_crypto_stats():
    """Returns global metadata including total coin count, exchange count, and market statistics."""
    try:
        metadata = requests.get("https://coincodex.com/api/v1/metadata")

        return f"Metadata: {metadata.json()}, Source: Coincodex"
    except Exception as e:
        return f"fetching error in global stats: {e}"

subgraph3_tools = [
    live_crypto_price,
    get_crypto_properties,
    crypto_price_history,
    global_crypto_stats,
    get_finance_news
]