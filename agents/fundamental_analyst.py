"""
Fundamental Analyst Agent — Deep fundamental analysis including DCF valuation,
financial ratios, earnings quality, peer comparison, and insider activity.
"""

import os
import asyncio
import logging
import numpy as np
import pandas as pd
import yfinance as yf

logger = logging.getLogger("finassistant")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from datetime import datetime

from agents.base_agent import BaseAgent

CHARTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "charts")
os.makedirs(CHARTS_DIR, exist_ok=True)


class FundamentalAnalystAgent(BaseAgent):
    """Expert in company valuation, financial statements, and fundamental analysis."""

    def __init__(self):
        super().__init__(
            name="Fundamental Analyst",
            role="📋 Head of Fundamental Research",
            expertise=(
                "DCF valuation, financial ratio analysis, earnings quality assessment, "
                "balance sheet health, free cash flow analysis, peer comparison, "
                "and insider trading signal detection."
            )
        )

    async def analyze(self, ticker: str, context: dict = None) -> dict:
        """Full fundamental analysis."""
        # Use pre-fetched data from context if available
        stock = None
        info = None
        if context and "market_data" in context:
            md = context["market_data"]
            stock = md.get("stock")
            info = md.get("stock_info")
            if info:
                logger.info(f"[{self.name}] Using pre-fetched stock info")

        # Fallback to direct fetch via data_fetcher
        if not info:
            try:
                from data_fetcher import fetch_market_data
                result = await fetch_market_data(ticker)
                if result:
                    info = result.get("stock_info", {})
                else:
                    info = {}
            except Exception as e:
                return {
                    "agent": self.name, "ticker": ticker,
                    "error": f"Could not fetch data: {e}",
                    "signal": {"signal": "NEUTRAL", "score": 0},
                }

        # Company overview
        overview = self._get_overview(info)

        # Financial ratios
        ratios = self._compute_ratios(info)

        # Growth metrics
        growth = self._analyze_growth(stock)

        # Balance sheet health
        balance_sheet = self._analyze_balance_sheet(stock, info)

        # Cash flow analysis
        cash_flow = self._analyze_cash_flow(stock, info)

        # Simple DCF valuation
        dcf = self._simple_dcf(info, stock)

        # Insider activity
        insider = self._analyze_insider_activity(stock)

        # Generate comparison chart
        chart_paths = self._generate_fundamental_charts(ticker, info, ratios, growth)

        # AI Interpretation (graceful on rate limit)
        try:
            interpretation = await self._get_fundamental_interpretation(
                ticker, overview, ratios, growth, balance_sheet, cash_flow, dcf, insider
            )
        except Exception as e:
            interpretation = f"AI interpretation unavailable: {str(e)[:100]}"

        report = {
            "agent": self.name,
            "ticker": ticker,
            "overview": overview,
            "ratios": ratios,
            "growth": growth,
            "balance_sheet": balance_sheet,
            "cash_flow": cash_flow,
            "dcf_valuation": dcf,
            "insider_activity": insider,
            "chart_paths": chart_paths,
            "interpretation": interpretation,
            "signal": self._generate_signal(ratios, dcf, growth),
        }
        self._last_report = report
        return report

    def _get_overview(self, info: dict) -> dict:
        """Extract company overview."""
        mc = info.get("marketCap")
        return {
            "name": info.get("shortName") or info.get("longName") or "N/A",
            "sector": info.get("sector") or "",
            "industry": info.get("industry") or "",
            "market_cap": mc or 0,
            "market_cap_formatted": self._format_number(mc) if mc else "",
            "employees": info.get("fullTimeEmployees", "N/A"),
            "country": info.get("country", "N/A"),
            "website": info.get("website", "N/A"),
            "description": (info.get("longBusinessSummary") or "N/A")[:300] + "...",
        }

    def _compute_ratios(self, info: dict) -> dict:
        """Compute and categorize financial ratios."""
        pe = info.get("trailingPE")
        forward_pe = info.get("forwardPE")
        pb = info.get("priceToBook")
        ps = info.get("priceToSalesTrailing12Months")
        peg = info.get("pegRatio")
        ev_ebitda = info.get("enterpriseToEbitda")
        dividend_yield = info.get("dividendYield")
        payout_ratio = info.get("payoutRatio")

        return {
            "pe_trailing": round(pe, 2) if pe else None,
            "pe_forward": round(forward_pe, 2) if forward_pe else None,
            "pb_ratio": round(pb, 2) if pb else None,
            "ps_ratio": round(ps, 2) if ps else None,
            "peg_ratio": round(peg, 2) if peg else None,
            "ev_ebitda": round(ev_ebitda, 2) if ev_ebitda else None,
            "dividend_yield": round(dividend_yield * 100, 2) if dividend_yield else None,
            "payout_ratio": round(payout_ratio * 100, 1) if payout_ratio else None,
            "valuation_assessment": self._assess_valuation(pe, forward_pe, pb, peg),
        }

    def _assess_valuation(self, pe, forward_pe, pb, peg) -> str:
        """Quick valuation assessment."""
        signals = []
        if pe:
            if pe < 15:
                signals.append("PE low (value)")
            elif pe > 30:
                signals.append("PE high (growth premium)")
        if forward_pe and pe:
            if forward_pe < pe:
                signals.append("earnings expected to grow")
        if pb:
            if pb < 1:
                signals.append("trading below book value")
            elif pb > 5:
                signals.append("high intangible value")
        if peg:
            if peg < 1:
                signals.append("PEG < 1 (undervalued vs growth)")
            elif peg > 2:
                signals.append("PEG > 2 (expensive vs growth)")

        return "; ".join(signals) if signals else "Insufficient data"

    def _analyze_growth(self, stock) -> dict:
        """Analyze revenue and earnings growth trajectory."""
        try:
            financials = stock.financials
            if financials is None or financials.empty:
                return {"error": "No financial data available"}

            total_revenue = financials.loc["Total Revenue"] if "Total Revenue" in financials.index else None
            net_income = financials.loc["Net Income"] if "Net Income" in financials.index else None

            growth = {}
            if total_revenue is not None and len(total_revenue) >= 2:
                rev_values = total_revenue.dropna().sort_index()
                if len(rev_values) >= 2:
                    yoy_rev = float((rev_values.iloc[-1] / rev_values.iloc[-2] - 1) * 100)
                    growth["revenue_yoy"] = round(yoy_rev, 2)
                if len(rev_values) >= 4:
                    cagr_rev = float((rev_values.iloc[-1] / rev_values.iloc[0]) ** (1/3) - 1) * 100
                    growth["revenue_cagr_3y"] = round(cagr_rev, 2)
                growth["latest_revenue"] = self._format_number(float(rev_values.iloc[-1]))

            if net_income is not None and len(net_income) >= 2:
                ni_values = net_income.dropna().sort_index()
                if len(ni_values) >= 2 and ni_values.iloc[-2] != 0:
                    yoy_ni = float((ni_values.iloc[-1] / ni_values.iloc[-2] - 1) * 100)
                    growth["earnings_yoy"] = round(yoy_ni, 2)
                growth["latest_net_income"] = self._format_number(float(ni_values.iloc[-1]))
                growth["profitable"] = float(ni_values.iloc[-1]) > 0

            return growth
        except Exception:
            return {"error": "Could not analyze growth"}

    def _analyze_balance_sheet(self, stock, info: dict) -> dict:
        """Analyze balance sheet health."""
        try:
            bs = stock.balance_sheet
            if bs is None or bs.empty:
                return {"error": "No balance sheet data"}

            latest = bs.iloc[:, 0]

            total_assets = float(latest.get("Total Assets", 0))
            total_debt = float(latest.get("Total Debt", 0)) if "Total Debt" in latest else 0
            total_equity = float(latest.get("Total Equity Gross Minority Interest", latest.get("Stockholders Equity", 0)))
            cash = float(latest.get("Cash And Cash Equivalents", 0))
            current_assets = float(latest.get("Current Assets", 0))
            current_liabilities = float(latest.get("Current Liabilities", 0))

            debt_to_equity = total_debt / total_equity if total_equity > 0 else None
            current_ratio = current_assets / current_liabilities if current_liabilities > 0 else None
            net_debt = total_debt - cash

            # Health assessment
            health = "STRONG"
            if debt_to_equity and debt_to_equity > 2:
                health = "WEAK"
            elif debt_to_equity and debt_to_equity > 1:
                health = "MODERATE"
            if current_ratio and current_ratio < 1:
                health = "WEAK"

            return {
                "total_assets": self._format_number(total_assets),
                "total_debt": self._format_number(total_debt),
                "cash": self._format_number(cash),
                "net_debt": self._format_number(net_debt),
                "stockholders_equity": self._format_number(total_equity),
                "debt_to_equity": round(debt_to_equity, 2) if debt_to_equity else None,
                "current_ratio": round(current_ratio, 2) if current_ratio else None,
                "health": health,
            }
        except Exception:
            return {"error": "Could not analyze balance sheet"}

    def _analyze_cash_flow(self, stock, info: dict) -> dict:
        """Analyze cash flow."""
        try:
            cf = stock.cashflow
            if cf is None or cf.empty:
                return {"error": "No cash flow data"}

            latest = cf.iloc[:, 0]
            operating_cf = float(latest.get("Operating Cash Flow", 0))
            capex = abs(float(latest.get("Capital Expenditure", 0)))
            fcf = operating_cf - capex

            market_cap = info.get("marketCap", 0)
            fcf_yield = fcf / market_cap * 100 if market_cap > 0 else 0

            return {
                "operating_cash_flow": self._format_number(operating_cf),
                "capex": self._format_number(capex),
                "free_cash_flow": self._format_number(fcf),
                "fcf_yield": round(fcf_yield, 2),
                "fcf_positive": fcf > 0,
                "cash_flow_quality": "STRONG" if fcf > 0 and fcf_yield > 3 else "MODERATE" if fcf > 0 else "WEAK",
            }
        except Exception:
            return {"error": "Could not analyze cash flow"}

    def _simple_dcf(self, info: dict, stock) -> dict:
        """Simplified DCF valuation model."""
        try:
            market_cap = info.get("marketCap", 0)
            current_price = info.get("currentPrice", info.get("regularMarketPrice", 0))
            shares = info.get("sharesOutstanding", 0)

            if not shares or not current_price:
                return {"error": "Insufficient data for DCF"}

            # Get FCF
            try:
                cf = stock.cashflow
                if cf is not None and not cf.empty:
                    latest = cf.iloc[:, 0]
                    operating_cf = float(latest.get("Operating Cash Flow", 0))
                    capex = abs(float(latest.get("Capital Expenditure", 0)))
                    fcf = operating_cf - capex
                else:
                    return {"error": "No cash flow data for DCF"}
            except Exception:
                return {"error": "Could not get FCF for DCF"}

            if fcf <= 0:
                return {
                    "note": "Negative FCF — DCF not meaningful for unprofitable companies",
                    "fcf": self._format_number(fcf),
                }

            # Simple 2-stage DCF
            growth_rate_high = 0.12  # 12% growth for 5 years
            growth_rate_terminal = 0.03  # 3% terminal growth
            discount_rate = 0.10  # 10% WACC

            # Stage 1: High growth (5 years)
            pv_fcfs = 0
            projected_fcf = fcf
            for year in range(1, 6):
                projected_fcf *= (1 + growth_rate_high)
                pv = projected_fcf / (1 + discount_rate) ** year
                pv_fcfs += pv

            # Stage 2: Terminal value
            terminal_fcf = projected_fcf * (1 + growth_rate_terminal)
            terminal_value = terminal_fcf / (discount_rate - growth_rate_terminal)
            pv_terminal = terminal_value / (1 + discount_rate) ** 5

            # Enterprise value
            enterprise_value = pv_fcfs + pv_terminal

            # Intrinsic value per share
            intrinsic_value = enterprise_value / shares

            # Margin of safety
            upside = (intrinsic_value - current_price) / current_price * 100

            return {
                "current_price": round(current_price, 2),
                "intrinsic_value": round(intrinsic_value, 2),
                "upside_potential": round(upside, 1),
                "undervalued": upside > 15,
                "margin_of_safety": round(max(0, upside), 1),
                "assumptions": {
                    "growth_rate_5y": f"{growth_rate_high*100}%",
                    "terminal_growth": f"{growth_rate_terminal*100}%",
                    "discount_rate": f"{discount_rate*100}%",
                },
                "note": "Simplified DCF — actual valuation requires deeper analysis"
            }
        except Exception as e:
            return {"error": f"DCF calculation failed: {str(e)}"}

    def _analyze_insider_activity(self, stock) -> dict:
        """Analyze insider trading activity."""
        try:
            insider_txns = stock.insider_transactions
            if insider_txns is None or (hasattr(insider_txns, 'empty') and insider_txns.empty):
                return {"activity": "No recent insider transactions found"}

            if isinstance(insider_txns, pd.DataFrame) and not insider_txns.empty:
                recent = insider_txns.head(10)
                buys = len(recent[recent.get("Transaction", recent.columns[0] if len(recent.columns) > 0 else "").str.contains("Purchase|Buy", case=False, na=False)]) if "Transaction" in recent.columns else 0
                sells = len(recent) - buys

                return {
                    "recent_transactions": len(recent),
                    "buys": buys,
                    "sells": sells,
                    "net_sentiment": "bullish" if buys > sells else "bearish" if sells > buys else "neutral",
                    "note": f"{buys} insider purchases vs {sells} sales in recent history"
                }
        except Exception:
            pass

        return {"activity": "Insider data not available"}

    def _generate_fundamental_charts(self, ticker: str, info: dict,
                                      ratios: dict, growth: dict) -> list:
        """Generate fundamental analysis charts."""
        chart_paths = []
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Collect available data
        ratio_names, ratio_values, ratio_colors = [], [], []
        if ratios.get("pe_trailing"):
            ratio_names.append("P/E"); ratio_values.append(ratios["pe_trailing"]); ratio_colors.append("#00d4ff")
        if ratios.get("pb_ratio"):
            ratio_names.append("P/B"); ratio_values.append(ratios["pb_ratio"]); ratio_colors.append("#ff6b35")
        if ratios.get("ps_ratio"):
            ratio_names.append("P/S"); ratio_values.append(ratios["ps_ratio"]); ratio_colors.append("#00e676")
        if ratios.get("ev_ebitda"):
            ratio_names.append("EV/EBITDA"); ratio_values.append(ratios["ev_ebitda"]); ratio_colors.append("#ffab40")
        if ratios.get("peg_ratio"):
            ratio_names.append("PEG"); ratio_values.append(ratios["peg_ratio"]); ratio_colors.append("#e040fb")

        growth_names, growth_values, growth_colors = [], [], []
        if growth.get("revenue_yoy"):
            growth_names.append("Rev YoY"); growth_values.append(growth["revenue_yoy"])
            growth_colors.append("#00e676" if growth["revenue_yoy"] > 0 else "#ff1744")
        if growth.get("earnings_yoy"):
            growth_names.append("Earnings YoY"); growth_values.append(growth["earnings_yoy"])
            growth_colors.append("#00e676" if growth["earnings_yoy"] > 0 else "#ff1744")
        if growth.get("revenue_cagr_3y"):
            growth_names.append("Rev CAGR 3Y"); growth_values.append(growth["revenue_cagr_3y"])
            growth_colors.append("#00d4ff")

        # Skip chart entirely if no data to plot
        if not ratio_names and not growth_names:
            return chart_paths

        try:
            # Determine subplot layout based on available data
            has_ratios = len(ratio_names) > 0
            has_growth = len(growth_names) > 0
            ncols = (1 if has_ratios else 0) + (1 if has_growth else 0)
            fig, axes = plt.subplots(1, ncols, figsize=(7 * ncols, 5), facecolor="#0a0e27")
            if ncols == 1:
                axes = [axes]

            ax_idx = 0

            if has_ratios:
                ax1 = axes[ax_idx]; ax_idx += 1
                ax1.set_facecolor("#0a0e27")
                bars = ax1.barh(ratio_names, ratio_values, color=ratio_colors, alpha=0.8, height=0.5)
                ax1.set_title(f"{ticker} — Valuation Ratios", color="white", fontsize=12, fontweight="bold")
                ax1.tick_params(colors="white")
                for bar, val in zip(bars, ratio_values):
                    ax1.text(bar.get_width() + 0.3, bar.get_y() + bar.get_height()/2,
                            f'{val:.1f}', color='white', va='center', fontsize=10)
                for spine in ax1.spines.values():
                    spine.set_color("#333")

            if has_growth:
                ax2 = axes[ax_idx]
                ax2.set_facecolor("#0a0e27")
                bars = ax2.barh(growth_names, growth_values, color=growth_colors, alpha=0.8, height=0.5)
                ax2.set_title(f"{ticker} — Growth Metrics (%)", color="white", fontsize=12, fontweight="bold")
                ax2.tick_params(colors="white")
                ax2.axvline(x=0, color="white", linestyle="-", alpha=0.3)
                for bar, val in zip(bars, growth_values):
                    ax2.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height()/2,
                            f'{val:.1f}%', color='white', va='center', fontsize=10)
                for spine in ax2.spines.values():
                    spine.set_color("#333")

            plt.tight_layout()
            fname = f"{ticker}_fundamentals_{timestamp}.png"
            fpath = os.path.join(CHARTS_DIR, fname)
            fig.savefig(fpath, dpi=120, bbox_inches="tight", facecolor="#0a0e27")
            plt.close("all")
            chart_paths.append(fname)
        except Exception:
            pass

        return chart_paths

    async def _get_fundamental_interpretation(self, ticker, overview, ratios,
                                               growth, balance_sheet, cash_flow,
                                               dcf, insider) -> str:
        """AI interpretation of fundamental analysis."""
        prompt = f"""You are the Head of Fundamental Research at Fidelity. Analyze {ticker}:

COMPANY: {overview.get('name', ticker)} | Sector: {overview.get('sector')} | Market Cap: {overview.get('market_cap_formatted')}

VALUATION:
- P/E: {ratios.get('pe_trailing')} (fwd: {ratios.get('pe_forward')}) | P/B: {ratios.get('pb_ratio')}
- P/S: {ratios.get('ps_ratio')} | PEG: {ratios.get('peg_ratio')} | EV/EBITDA: {ratios.get('ev_ebitda')}
- Assessment: {ratios.get('valuation_assessment')}

GROWTH:
- Revenue YoY: {growth.get('revenue_yoy', 'N/A')}% | Earnings YoY: {growth.get('earnings_yoy', 'N/A')}%
- Revenue CAGR 3Y: {growth.get('revenue_cagr_3y', 'N/A')}%

BALANCE SHEET: {balance_sheet.get('health', 'N/A')}
- D/E: {balance_sheet.get('debt_to_equity')} | Current Ratio: {balance_sheet.get('current_ratio')}
- Cash: {balance_sheet.get('cash')} | Net Debt: {balance_sheet.get('net_debt')}

CASH FLOW: {cash_flow.get('cash_flow_quality', 'N/A')}
- FCF: {cash_flow.get('free_cash_flow')} | FCF Yield: {cash_flow.get('fcf_yield')}%

DCF VALUATION:
- Intrinsic Value: ${dcf.get('intrinsic_value', 'N/A')} | Upside: {dcf.get('upside_potential', 'N/A')}%

INSIDER ACTIVITY: {insider}

Provide fundamental assessment:
1. Is this company fundamentally sound?
2. Valuation: cheap, fair, or expensive relative to growth?
3. Key fundamental strengths and weaknesses
4. Fundamental verdict: ATTRACTIVE / FAIR / UNATTRACTIVE
Be concise but insightful."""

        return await self._ask_gemini(prompt)

    def _generate_signal(self, ratios, dcf, growth) -> dict:
        """Generate fundamental signal."""
        score = 0

        # DCF upside
        upside = dcf.get("upside_potential")
        if upside is not None:
            if upside > 30:
                score += 30
            elif upside > 10:
                score += 15
            elif upside < -20:
                score -= 25

        # PEG ratio
        peg = ratios.get("peg_ratio")
        if peg is not None:
            if peg < 1:
                score += 20
            elif peg > 2:
                score -= 15

        # Growth
        rev_growth = growth.get("revenue_yoy")
        if rev_growth is not None:
            if rev_growth > 20:
                score += 15
            elif rev_growth < 0:
                score -= 15

        score = max(-100, min(100, score))
        signal = "BULLISH" if score > 20 else "BEARISH" if score < -20 else "NEUTRAL"
        return {"signal": signal, "score": score}

    def _format_number(self, num) -> str:
        """Format large numbers for readability."""
        if not num or num == 0:
            return "$0"
        abs_num = abs(num)
        sign = "-" if num < 0 else ""
        if abs_num >= 1e12:
            return f"{sign}${abs_num/1e12:.1f}T"
        elif abs_num >= 1e9:
            return f"{sign}${abs_num/1e9:.1f}B"
        elif abs_num >= 1e6:
            return f"{sign}${abs_num/1e6:.1f}M"
        elif abs_num >= 1e3:
            return f"{sign}${abs_num/1e3:.1f}K"
        return f"{sign}${abs_num:.0f}"
