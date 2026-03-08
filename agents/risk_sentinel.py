"""
Risk Sentinel Agent — Risk management, stress testing, VaR analysis,
critical event detection, and risk-adjusted position sizing.
"""

import asyncio
import logging
import numpy as np
import pandas as pd
import yfinance as yf
from agents.base_agent import BaseAgent

logger = logging.getLogger("finassistant")


class RiskSentinelAgent(BaseAgent):
    """Expert in risk assessment, stress testing, and critical event detection."""

    def __init__(self):
        super().__init__(
            name="Risk Sentinel",
            role="⚠️ Chief Risk Officer",
            expertise=(
                "Value-at-Risk modeling, maximum drawdown analysis, stress testing "
                "(2008 financial crisis, COVID crash, sector-specific scenarios), "
                "liquidity risk, critical event detection, and position sizing."
            )
        )

    async def analyze(self, ticker: str, context: dict = None) -> dict:
        """Full risk assessment."""
        # Use pre-fetched data from context if available
        data = None
        if context and "market_data" in context:
            data = context["market_data"].get("data_2y")
            if data is not None:
                logger.info(f"[{self.name}] Using pre-fetched 2y data ({len(data)} rows)")

        # Fallback to direct fetch
        if data is None or (hasattr(data, 'empty') and data.empty):
            data = await self._fetch_data(ticker)

        if data is None:
            return {"error": f"Could not fetch data for {ticker}"}

        returns = data["Close"].pct_change().dropna()
        current_price = float(data["Close"].iloc[-1])

        # VaR Analysis
        var_analysis = self._var_analysis(returns, current_price)

        # Drawdown Analysis
        drawdown = self._drawdown_analysis(data)

        # Stress Testing
        stress_tests = self._stress_test(returns, current_price)

        # Liquidity Assessment
        liquidity = self._liquidity_assessment(data)

        # Volatility Regime
        vol_regime = self._volatility_regime(returns)

        # Critical Events Detection
        try:
            critical_events = await self._detect_critical_events(ticker, context)
        except Exception as e:
            critical_events = [{"event": f"Detection unavailable: {str(e)[:80]}"}]

        # Position Sizing Recommendation
        position_sizing = self._position_sizing(var_analysis, current_price)

        # Overall Risk Score
        risk_score = self._calculate_risk_score(
            var_analysis, drawdown, liquidity, vol_regime, critical_events
        )

        # AI Interpretation
        try:
            interpretation = await self._get_risk_interpretation(
                ticker, var_analysis, drawdown, stress_tests,
                liquidity, vol_regime, critical_events, risk_score
            )
        except Exception as e:
            interpretation = f"Risk interpretation unavailable: {str(e)[:100]}"

        report = {
            "agent": self.name,
            "ticker": ticker,
            "risk_score": risk_score,
            "var_analysis": var_analysis,
            "drawdown": drawdown,
            "stress_tests": stress_tests,
            "liquidity": liquidity,
            "volatility_regime": vol_regime,
            "critical_events": critical_events,
            "position_sizing": position_sizing,
            "interpretation": interpretation,
            "signal": {"signal": risk_score["level"], "score": -risk_score["score"]},
        }
        self._last_report = report
        return report

    async def _fetch_data(self, ticker: str) -> pd.DataFrame:
        """Fallback fetch if no pre-fetched data available."""
        from data_fetcher import fetch_market_data
        try:
            result = await fetch_market_data(ticker)
            if result and "data_2y" in result:
                return result["data_2y"]
            return None
        except Exception as e:
            logger.error(f"[{self.name}] Data fetch failed: {e}")
            return None

    def _var_analysis(self, returns: pd.Series, current_price: float) -> dict:
        """Comprehensive Value-at-Risk analysis."""
        # Historical VaR
        var_90_hist = float(np.percentile(returns, 10))
        var_95_hist = float(np.percentile(returns, 5))
        var_99_hist = float(np.percentile(returns, 1))

        # Parametric VaR (assuming normal distribution)
        mu = float(returns.mean())
        sigma = float(returns.std())
        from scipy.stats import norm
        var_95_param = mu - norm.ppf(0.95) * sigma
        var_99_param = mu - norm.ppf(0.99) * sigma

        # Conditional VaR (Expected Shortfall)
        cvar_95 = float(returns[returns <= var_95_hist].mean())
        cvar_99 = float(returns[returns <= var_99_hist].mean()) if len(returns[returns <= var_99_hist]) > 0 else var_99_hist

        return {
            "historical": {
                "var_90": {"pct": round(var_90_hist * 100, 2), "dollar": round(current_price * abs(var_90_hist), 2)},
                "var_95": {"pct": round(var_95_hist * 100, 2), "dollar": round(current_price * abs(var_95_hist), 2)},
                "var_99": {"pct": round(var_99_hist * 100, 2), "dollar": round(current_price * abs(var_99_hist), 2)},
            },
            "parametric": {
                "var_95": round(var_95_param * 100, 2),
                "var_99": round(var_99_param * 100, 2),
            },
            "cvar": {
                "cvar_95": round(cvar_95 * 100, 2),
                "cvar_99": round(cvar_99 * 100, 2),
            },
            "interpretation": (
                f"On a $10,000 position, you could lose up to "
                f"${round(10000 * abs(var_95_hist), 0):.0f} on 1 in 20 days (95% VaR) "
                f"or ${round(10000 * abs(var_99_hist), 0):.0f} on 1 in 100 days (99% VaR)."
            )
        }

    def _drawdown_analysis(self, data: pd.DataFrame) -> dict:
        """Analyze drawdowns from all-time and recent highs."""
        close = data["Close"]
        cumulative = close / close.iloc[0]
        rolling_max = cumulative.expanding().max()
        drawdown = (cumulative - rolling_max) / rolling_max

        max_dd = float(drawdown.min())
        max_dd_date = str(drawdown.idxmin().date()) if hasattr(drawdown.idxmin(), 'date') else str(drawdown.idxmin())

        # Current drawdown from 52-week high
        high_52w = float(close.tail(252).max())
        current = float(close.iloc[-1])
        current_dd = (current - high_52w) / high_52w * 100

        # Recovery analysis
        at_ath = current >= high_52w * 0.98

        # Average drawdown duration
        in_dd = drawdown < -0.05  # Count periods with >5% drawdown
        dd_pct = float(in_dd.sum() / len(in_dd) * 100)

        return {
            "max_drawdown": round(max_dd * 100, 2),
            "max_drawdown_date": max_dd_date,
            "current_drawdown_from_52w_high": round(current_dd, 2),
            "high_52w": round(high_52w, 2),
            "at_all_time_high": at_ath,
            "time_in_drawdown_pct": round(dd_pct, 1),
        }

    def _stress_test(self, returns: pd.Series, current_price: float) -> list:
        """Simulate historical crash scenarios."""
        scenarios = [
            {"name": "2008 Financial Crisis", "shock": -0.38, "duration": "6 months",
             "description": "Lehman Brothers collapse, global financial meltdown"},
            {"name": "COVID-19 Crash (Mar 2020)", "shock": -0.34, "duration": "1 month",
             "description": "Pandemic panic, fastest bear market in history"},
            {"name": "Dot-Com Bust (2000)", "shock": -0.45, "duration": "2 years",
             "description": "Tech bubble burst, NASDAQ lost 78%"},
            {"name": "Flash Crash (2010)", "shock": -0.09, "duration": "1 day",
             "description": "Market dropped 9% in minutes"},
            {"name": "Fed Rate Shock", "shock": -0.15, "duration": "3 months",
             "description": "Unexpected aggressive rate hike"},
            {"name": "Black Swan (-3σ)", "shock": float(returns.mean() - 3 * returns.std()) * 20, "duration": "1 month",
             "description": "3 standard deviation move sustained for 20 days"},
        ]

        results = []
        for s in scenarios:
            stressed_price = round(current_price * (1 + s["shock"]), 2)
            loss_per_1000 = round(1000 * abs(s["shock"]), 2)
            results.append({
                "scenario": s["name"],
                "description": s["description"],
                "price_impact": round(s["shock"] * 100, 1),
                "stressed_price": stressed_price,
                "loss_per_1000_invested": loss_per_1000,
                "duration": s["duration"],
            })

        return results

    def _liquidity_assessment(self, data: pd.DataFrame) -> dict:
        """Assess liquidity risk."""
        volume = data["Volume"]
        avg_vol_20 = float(volume.tail(20).mean())
        avg_vol_60 = float(volume.tail(60).mean())
        current_vol = float(volume.iloc[-1])

        # Bid-ask proxy (using daily range / close)
        spread_proxy = float(
            ((data["High"] - data["Low"]) / data["Close"]).tail(20).mean() * 100
        )

        # Classify liquidity
        if avg_vol_20 > 10_000_000:
            level = "VERY HIGH"
        elif avg_vol_20 > 1_000_000:
            level = "HIGH"
        elif avg_vol_20 > 100_000:
            level = "MODERATE"
        else:
            level = "LOW"

        return {
            "avg_volume_20d": int(avg_vol_20),
            "avg_volume_60d": int(avg_vol_60),
            "current_volume": int(current_vol),
            "volume_trend": "increasing" if avg_vol_20 > avg_vol_60 else "decreasing",
            "spread_proxy": round(spread_proxy, 3),
            "liquidity_level": level,
        }

    def _volatility_regime(self, returns: pd.Series) -> dict:
        """Detect current volatility regime."""
        vol_20 = float(returns.tail(20).std() * np.sqrt(252) * 100)
        vol_60 = float(returns.tail(60).std() * np.sqrt(252) * 100)
        vol_252 = float(returns.std() * np.sqrt(252) * 100)

        # Regime classification
        if vol_20 > vol_252 * 1.5:
            regime = "HIGH VOLATILITY"
        elif vol_20 < vol_252 * 0.6:
            regime = "LOW VOLATILITY"
        else:
            regime = "NORMAL"

        vol_expanding = vol_20 > vol_60

        return {
            "current_vol_20d": round(vol_20, 2),
            "current_vol_60d": round(vol_60, 2),
            "historical_vol": round(vol_252, 2),
            "regime": regime,
            "vol_expanding": vol_expanding,
            "vol_ratio": round(vol_20 / vol_252, 2) if vol_252 > 0 else 1.0,
        }

    async def _detect_critical_events(self, ticker: str, context: dict = None) -> list:
        """Detect upcoming critical events that could move the stock."""
        prompt = f"""For {ticker}, identify upcoming critical events that could significantly impact the stock price.
Check for:
1. Earnings report dates (next expected)
2. Ex-dividend dates
3. FDA decisions (if biotech/pharma)
4. Regulatory rulings
5. Major product launches
6. Analyst day / investor day
7. Index inclusion/exclusion
8. Insider trading lock-up expirations
9. Major legal proceedings

Return as JSON array:
[{{"event": "name", "expected_date": "YYYY-MM-DD or approximate", "impact": "HIGH|MEDIUM|LOW", "direction": "positive|negative|uncertain", "description": "brief description"}}]

If no critical events are found, return an empty array []."""

        result = await self._ask_gemini_with_search(prompt)
        try:
            import json
            text = result.strip()
            if text.startswith("```"):
                text = text.split("\n", 1)[1] if "\n" in text else text[3:]
            if text.endswith("```"):
                text = text[:-3]
            text = text.strip()
            if text.startswith("json"):
                text = text[4:].strip()
            events = json.loads(text)
            if isinstance(events, list):
                return events
        except Exception:
            pass
        return [{"event": "Events analysis completed", "raw": result[:300]}]

    def _position_sizing(self, var_analysis: dict, current_price: float) -> dict:
        """Recommend position size based on risk."""
        var_95_pct = abs(var_analysis["historical"]["var_95"]["pct"])

        # For a $10,000 portfolio with 2% max risk per trade
        portfolio = 10000
        max_risk = portfolio * 0.02  # $200

        # Position size = max_risk / (VaR per share)
        var_per_share = current_price * var_95_pct / 100
        if var_per_share > 0:
            shares = int(max_risk / var_per_share)
            position_value = shares * current_price
        else:
            shares = 0
            position_value = 0

        return {
            "portfolio_assumption": portfolio,
            "max_risk_per_trade": max_risk,
            "recommended_shares": shares,
            "position_value": round(position_value, 2),
            "position_pct_of_portfolio": round(position_value / portfolio * 100, 1) if portfolio > 0 else 0,
            "stop_loss_pct": round(var_95_pct, 2),
        }

    def _calculate_risk_score(self, var_analysis, drawdown, liquidity, vol_regime, events) -> dict:
        """Calculate overall risk score (0-100, higher = more risky)."""
        score = 0

        # VaR contribution (0-25)
        var_95 = abs(var_analysis["historical"]["var_95"]["pct"])
        if var_95 > 5:
            score += 25
        elif var_95 > 3:
            score += 15
        else:
            score += 5

        # Drawdown contribution (0-25)
        dd = abs(drawdown["current_drawdown_from_52w_high"])
        if dd > 30:
            score += 25
        elif dd > 15:
            score += 15
        elif dd > 5:
            score += 8

        # Volatility contribution (0-25)
        if vol_regime["regime"] == "HIGH VOLATILITY":
            score += 25
        elif vol_regime["regime"] == "NORMAL":
            score += 10
        else:
            score += 5

        # Liquidity contribution (0-15)
        if liquidity["liquidity_level"] == "LOW":
            score += 15
        elif liquidity["liquidity_level"] == "MODERATE":
            score += 8
        else:
            score += 2

        # Events contribution (0-10)
        high_impact_events = sum(1 for e in events if isinstance(e, dict) and e.get("impact") == "HIGH")
        score += min(10, high_impact_events * 5)

        # Classify
        if score >= 70:
            level = "CRITICAL"
        elif score >= 50:
            level = "HIGH"
        elif score >= 30:
            level = "MEDIUM"
        else:
            level = "LOW"

        return {"score": score, "level": level, "max": 100}

    async def _get_risk_interpretation(self, ticker, var_analysis, drawdown,
                                        stress_tests, liquidity, vol_regime,
                                        events, risk_score) -> str:
        """AI interpretation of risk assessment."""
        stress_text = "\n".join(
            f"  - {s['scenario']}: {s['price_impact']}% → ${s['stressed_price']}"
            for s in stress_tests[:4]
        )

        prompt = f"""You are the Chief Risk Officer at a major asset manager. Assess {ticker}:

RISK SCORE: {risk_score['score']}/100 ({risk_score['level']})

VaR (95%): {var_analysis['historical']['var_95']['pct']}% daily
Current Drawdown from 52W High: {drawdown['current_drawdown_from_52w_high']}%
Max Historical Drawdown: {drawdown['max_drawdown']}%
Volatility Regime: {vol_regime['regime']} (20d vol: {vol_regime['current_vol_20d']}%)
Liquidity: {liquidity['liquidity_level']} (avg volume: {liquidity['avg_volume_20d']:,})

STRESS TESTS:
{stress_text}

Provide CRO assessment:
1. Risk verdict: Is this an acceptable risk for a moderate investor?
2. Key risk factors to watch
3. Hedging suggestions (if needed)
4. Position sizing advice
Be direct and actionable — like a CRO briefing to the investment committee."""

        return await self._ask_gemini(prompt)
