"""
Market Data Fetcher — Direct HTTP-based data fetching from Yahoo Finance.

Bypasses the yfinance library entirely to avoid rate-limiting issues.
Uses proper User-Agent headers, session cookies, and crumb authentication.
"""

import asyncio
import logging
import time
import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

logger = logging.getLogger("finassistant")

# Browser-like headers to avoid bot detection
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json,text/html,application/xhtml+xml",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate",
    "Referer": "https://finance.yahoo.com/",
    "Origin": "https://finance.yahoo.com",
}

# Period mapping to seconds
_PERIOD_MAP = {
    "1mo": 30 * 86400,
    "3mo": 90 * 86400,
    "6mo": 180 * 86400,
    "1y": 365 * 86400,
    "2y": 730 * 86400,
    "5y": 1825 * 86400,
}


class MarketDataFetcher:
    """Fetches market data directly from Yahoo Finance HTTP API."""

    def __init__(self):
        self._session = None
        self._crumb = None
        self._crumb_ts = 0
        self._crumb_ttl = 1800  # Refresh crumb every 30 min

    def _get_session(self) -> requests.Session:
        """Get or create an HTTP session with cookies."""
        if self._session is None:
            self._session = requests.Session()
            self._session.headers.update(_HEADERS)
            # Hit Yahoo Finance homepage to get cookies
            try:
                resp = self._session.get(
                    "https://finance.yahoo.com/", timeout=10
                )
                resp.raise_for_status()
                logger.info("[DataFetcher] Session initialized with cookies")
            except Exception as e:
                logger.warning(f"[DataFetcher] Cookie init failed: {e}")
        return self._session

    def _get_crumb(self) -> str:
        """Get Yahoo Finance crumb for authenticated API calls."""
        now = time.time()
        if self._crumb and (now - self._crumb_ts) < self._crumb_ttl:
            return self._crumb

        session = self._get_session()
        try:
            resp = session.get(
                "https://query2.finance.yahoo.com/v1/test/getcrumb",
                timeout=10
            )
            if resp.status_code == 200 and resp.text:
                self._crumb = resp.text.strip()
                self._crumb_ts = now
                logger.info(f"[DataFetcher] Got crumb: {self._crumb[:8]}...")
                return self._crumb
        except Exception as e:
            logger.warning(f"[DataFetcher] Crumb fetch failed: {e}")

        return ""

    def _fetch_chart_data(self, ticker: str, period: str = "2y",
                           interval: str = "1d") -> pd.DataFrame:
        """Fetch OHLCV data from Yahoo Finance chart API (synchronous)."""
        session = self._get_session()

        # Calculate time range
        seconds = _PERIOD_MAP.get(period, 730 * 86400)
        end_ts = int(time.time())
        start_ts = end_ts - seconds

        # Try the v8 chart API (most reliable)
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
        params = {
            "period1": start_ts,
            "period2": end_ts,
            "interval": interval,
            "includePrePost": "false",
            "events": "div,splits",
        }

        crumb = self._get_crumb()
        if crumb:
            params["crumb"] = crumb

        try:
            resp = session.get(url, params=params, timeout=15)

            if resp.status_code == 429:
                logger.warning(f"[DataFetcher] v8 API rate limited for {ticker}, trying v7...")
                return self._fetch_chart_v7(ticker, start_ts, end_ts, interval)

            resp.raise_for_status()
            data = resp.json()

            chart = data.get("chart", {})
            result = chart.get("result", [])
            if not result:
                error = chart.get("error", {})
                logger.error(f"[DataFetcher] No chart data: {error}")
                return pd.DataFrame()

            return self._parse_chart_response(result[0])

        except requests.exceptions.HTTPError as e:
            if "429" in str(e):
                logger.warning(f"[DataFetcher] Rate limited, trying v7 fallback...")
                return self._fetch_chart_v7(ticker, start_ts, end_ts, interval)
            logger.error(f"[DataFetcher] Chart API error: {e}")
            return pd.DataFrame()
        except Exception as e:
            logger.error(f"[DataFetcher] Chart fetch failed: {e}")
            return pd.DataFrame()

    def _fetch_chart_v7(self, ticker: str, start_ts: int, end_ts: int,
                         interval: str = "1d") -> pd.DataFrame:
        """Fallback to v7 download API."""
        session = self._get_session()
        url = f"https://query1.finance.yahoo.com/v7/finance/download/{ticker}"
        params = {
            "period1": start_ts,
            "period2": end_ts,
            "interval": interval,
            "events": "history",
            "includeAdjustedClose": "true",
        }
        crumb = self._get_crumb()
        if crumb:
            params["crumb"] = crumb

        try:
            resp = session.get(url, params=params, timeout=15)
            resp.raise_for_status()

            from io import StringIO
            df = pd.read_csv(StringIO(resp.text))
            if df.empty:
                return pd.DataFrame()

            df["Date"] = pd.to_datetime(df["Date"])
            df.set_index("Date", inplace=True)
            df.index = df.index.tz_localize(None) if df.index.tz else df.index
            return df

        except Exception as e:
            logger.error(f"[DataFetcher] v7 download failed: {e}")
            return pd.DataFrame()

    def _parse_chart_response(self, result: dict) -> pd.DataFrame:
        """Parse Yahoo Finance v8 chart API response into DataFrame."""
        timestamps = result.get("timestamp", [])
        if not timestamps:
            return pd.DataFrame()

        quote = result.get("indicators", {}).get("quote", [{}])[0]
        adjclose_list = result.get("indicators", {}).get("adjclose", [{}])
        adjclose = adjclose_list[0].get("adjclose", []) if adjclose_list else []

        df = pd.DataFrame({
            "Open": quote.get("open", []),
            "High": quote.get("high", []),
            "Low": quote.get("low", []),
            "Close": quote.get("close", []),
            "Volume": quote.get("volume", []),
        })

        if adjclose:
            df["Adj Close"] = adjclose

        # Set datetime index
        df.index = pd.to_datetime(
            [datetime.utcfromtimestamp(ts) for ts in timestamps]
        )
        df.index.name = "Date"

        # Remove rows with all NaN values
        df.dropna(subset=["Close"], inplace=True)

        # Ensure numeric types
        for col in ["Open", "High", "Low", "Close", "Volume"]:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

        return df

    def _fetch_stock_info(self, ticker: str) -> dict:
        """Fetch stock info (company details, financials) from Yahoo Finance."""
        session = self._get_session()

        url = f"https://query2.finance.yahoo.com/v10/finance/quoteSummary/{ticker}"
        params = {
            "modules": (
                "assetProfile,summaryProfile,summaryDetail,price,"
                "financialData,defaultKeyStatistics,calendarEvents,"
                "incomeStatementHistory,balanceSheetHistory,"
                "cashflowStatementHistory,recommendationTrend,"
                "earningsHistory,earningsTrend,insiderHolders,"
                "insiderTransactions"
            ),
        }

        crumb = self._get_crumb()
        if crumb:
            params["crumb"] = crumb

        try:
            resp = session.get(url, params=params, timeout=15)
            resp.raise_for_status()
            data = resp.json()

            result = data.get("quoteSummary", {}).get("result", [])
            if not result:
                logger.warning(f"[DataFetcher] No quote summary for {ticker}")
                return {}

            # Flatten all modules into a single dict
            info = {}
            modules = result[0]

            # Map module data to yfinance-compatible keys
            info.update(self._extract_summary_detail(modules))
            info.update(self._extract_profile(modules))
            info.update(self._extract_financial_data(modules))
            info.update(self._extract_key_statistics(modules))
            info.update(self._extract_insider_data(modules))
            # Price module as fallback for marketCap, shortName, etc
            self._apply_price_fallbacks(info, modules)

            return info

        except Exception as e:
            logger.error(f"[DataFetcher] Stock info fetch failed: {e}")
            return {}

    def _extract_summary_detail(self, modules: dict) -> dict:
        """Extract summary detail fields."""
        sd = modules.get("summaryDetail", {})
        return {
            "marketCap": self._raw_val(sd.get("marketCap")),
            "trailingPE": self._raw_val(sd.get("trailingPE")),
            "forwardPE": self._raw_val(sd.get("forwardPE")),
            "dividendYield": self._raw_val(sd.get("dividendYield")),
            "beta": self._raw_val(sd.get("beta")),
            "fiftyTwoWeekHigh": self._raw_val(sd.get("fiftyTwoWeekHigh")),
            "fiftyTwoWeekLow": self._raw_val(sd.get("fiftyTwoWeekLow")),
            "previousClose": self._raw_val(sd.get("previousClose")),
            "volume": self._raw_val(sd.get("volume")),
            "averageVolume": self._raw_val(sd.get("averageVolume")),
            "priceToSalesTrailing12Months": self._raw_val(sd.get("priceToSalesTrailing12Months")),
        }

    def _apply_price_fallbacks(self, info: dict, modules: dict):
        """Fill missing fields from the 'price' module (always has marketCap, shortName)."""
        price = modules.get("price", {})
        if not price:
            return

        # Market cap — most reliable source
        if not info.get("marketCap"):
            info["marketCap"] = self._raw_val(price.get("marketCap"))

        # Short name
        if not info.get("shortName"):
            info["shortName"] = price.get("shortName", "")

        # Long name
        if not info.get("longName"):
            info["longName"] = price.get("longName", "")

        # Regular market price
        if not info.get("regularMarketPrice"):
            info["regularMarketPrice"] = self._raw_val(price.get("regularMarketPrice"))

        # Currency
        if not info.get("currency"):
            info["currency"] = price.get("currency", "USD")

    def _extract_profile(self, modules: dict) -> dict:
        """Extract company profile."""
        ap = modules.get("assetProfile", {})
        sp = modules.get("summaryProfile", {})
        profile = ap if ap else sp
        return {
            "shortName": profile.get("name", profile.get("shortName", "")),
            "longName": profile.get("longName", profile.get("name", "")),
            "sector": profile.get("sector", ""),
            "industry": profile.get("industry", ""),
            "country": profile.get("country", ""),
            "fullTimeEmployees": profile.get("fullTimeEmployees"),
            "longBusinessSummary": profile.get("longBusinessSummary", ""),
            "website": profile.get("website", ""),
        }

    def _extract_financial_data(self, modules: dict) -> dict:
        """Extract financial data."""
        fd = modules.get("financialData", {})
        return {
            "currentPrice": self._raw_val(fd.get("currentPrice")),
            "targetHighPrice": self._raw_val(fd.get("targetHighPrice")),
            "targetLowPrice": self._raw_val(fd.get("targetLowPrice")),
            "targetMeanPrice": self._raw_val(fd.get("targetMeanPrice")),
            "recommendationMean": self._raw_val(fd.get("recommendationMean")),
            "recommendationKey": fd.get("recommendationKey", ""),
            "totalRevenue": self._raw_val(fd.get("totalRevenue")),
            "revenuePerShare": self._raw_val(fd.get("revenuePerShare")),
            "revenueGrowth": self._raw_val(fd.get("revenueGrowth")),
            "grossMargins": self._raw_val(fd.get("grossMargins")),
            "ebitdaMargins": self._raw_val(fd.get("ebitdaMargins")),
            "operatingMargins": self._raw_val(fd.get("operatingMargins")),
            "profitMargins": self._raw_val(fd.get("profitMargins")),
            "returnOnEquity": self._raw_val(fd.get("returnOnEquity")),
            "returnOnAssets": self._raw_val(fd.get("returnOnAssets")),
            "operatingCashflow": self._raw_val(fd.get("operatingCashflow")),
            "freeCashflow": self._raw_val(fd.get("freeCashflow")),
            "totalCash": self._raw_val(fd.get("totalCash")),
            "totalDebt": self._raw_val(fd.get("totalDebt")),
            "debtToEquity": self._raw_val(fd.get("debtToEquity")),
            "currentRatio": self._raw_val(fd.get("currentRatio")),
            "earningsGrowth": self._raw_val(fd.get("earningsGrowth")),
            "ebitda": self._raw_val(fd.get("ebitda")),
            "totalCashPerShare": self._raw_val(fd.get("totalCashPerShare")),
        }

    def _extract_key_statistics(self, modules: dict) -> dict:
        """Extract key statistics."""
        ks = modules.get("defaultKeyStatistics", {})
        return {
            "trailingEps": self._raw_val(ks.get("trailingEps")),
            "forwardEps": self._raw_val(ks.get("forwardEps")),
            "pegRatio": self._raw_val(ks.get("pegRatio")),
            "priceToBook": self._raw_val(ks.get("priceToBook")),
            "enterpriseValue": self._raw_val(ks.get("enterpriseValue")),
            "enterpriseToRevenue": self._raw_val(ks.get("enterpriseToRevenue")),
            "enterpriseToEbitda": self._raw_val(ks.get("enterpriseToEbitda")),
            "bookValue": self._raw_val(ks.get("bookValue")),
            "sharesOutstanding": self._raw_val(ks.get("sharesOutstanding")),
            "floatShares": self._raw_val(ks.get("floatShares")),
            "shortRatio": self._raw_val(ks.get("shortRatio")),
            "shortPercentOfFloat": self._raw_val(ks.get("shortPercentOfFloat")),
            "heldPercentInsiders": self._raw_val(ks.get("heldPercentInsiders")),
            "heldPercentInstitutions": self._raw_val(ks.get("heldPercentInstitutions")),
        }

    def _extract_insider_data(self, modules: dict) -> dict:
        """Extract insider transaction data."""
        it = modules.get("insiderTransactions", {})
        transactions = it.get("transactions", [])

        insider_buys = 0
        insider_sells = 0
        for t in transactions[:20]:  # Last 20 transactions
            shares = self._raw_val(t.get("shares"))
            if shares and shares > 0:
                insider_buys += 1
            elif shares and shares < 0:
                insider_sells += 1

        return {
            "insider_buys_6m": insider_buys,
            "insider_sells_6m": insider_sells,
            "insider_transactions": transactions[:10],
        }

    @staticmethod
    def _raw_val(v):
        """Extract raw value from Yahoo Finance's {raw: X, fmt: Y} format."""
        if v is None:
            return None
        if isinstance(v, dict):
            return v.get("raw", v.get("value"))
        return v


# Global singleton
_fetcher = MarketDataFetcher()


async def fetch_market_data(ticker: str) -> dict:
    """Fetch all market data for a ticker. Main entry point.

    Returns a dict with:
        - data_1y: 1 year of OHLCV data
        - data_2y: 2 years of OHLCV data
        - stock_info: Company info dict (yfinance-compatible keys)
        - ticker: The ticker symbol
    """
    logger.info(f"[DataFetcher] Fetching all data for {ticker}...")

    # Fetch OHLCV in a thread (blocking IO)
    data_2y = await asyncio.to_thread(_fetcher._fetch_chart_data, ticker, "2y", "1d")

    if data_2y is None or data_2y.empty:
        logger.error(f"[DataFetcher] No OHLCV data for {ticker}")
        return None

    # Create 1-year subset
    if len(data_2y) > 0:
        one_year_ago = data_2y.index[-1] - pd.Timedelta(days=365)
        data_1y = data_2y[data_2y.index >= one_year_ago].copy()
    else:
        data_1y = data_2y.copy()

    logger.info(f"[DataFetcher] Got {len(data_2y)} rows (2y), {len(data_1y)} rows (1y)")

    # Fetch stock info in a thread
    info = await asyncio.to_thread(_fetcher._fetch_stock_info, ticker)
    logger.info(f"[DataFetcher] Got stock info with {len(info)} fields")

    return {
        "data_1y": data_1y,
        "data_2y": data_2y,
        "stock_info": info,
        "ticker": ticker,
    }


async def fetch_benchmark_data(ticker: str, period: str = "1y") -> pd.DataFrame:
    """Fetch benchmark data for correlation analysis."""
    df = await asyncio.to_thread(_fetcher._fetch_chart_data, ticker, period, "1d")
    return df if df is not None and not df.empty else pd.DataFrame()
