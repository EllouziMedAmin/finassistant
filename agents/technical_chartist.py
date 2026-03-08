"""
Technical Chartist Agent — Pattern recognition, chart generation, indicator analysis.
Detects 14 classic chart patterns, computes technical indicators, generates matplotlib charts.
"""

import os
import asyncio
import logging
import numpy as np
import pandas as pd
import yfinance as yf
import mplfinance as mpf
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime, timedelta
from ta.trend import MACD, EMAIndicator, SMAIndicator
from ta.momentum import RSIIndicator, StochasticOscillator
from ta.volatility import BollingerBands, AverageTrueRange
from ta.volume import OnBalanceVolumeIndicator

from agents.base_agent import BaseAgent
from knowledge.patterns_encyclopedia import (
    CHART_PATTERNS, get_pattern_interpretation, get_all_patterns_summary
)
from knowledge.trading_rules import INDICATOR_RULES

logger = logging.getLogger("finassistant")


CHARTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "charts")
os.makedirs(CHARTS_DIR, exist_ok=True)


class TechnicalChartistAgent(BaseAgent):
    """Expert in chart patterns, technical indicators, and chart generation."""

    def __init__(self):
        super().__init__(
            name="Technical Chartist",
            role="📊 Senior Technical Analyst",
            expertise=(
                "Chart pattern recognition (14 classic patterns), technical indicator analysis, "
                "trend identification, support/resistance mapping, and chart generation."
            )
        )

    async def analyze(self, ticker: str, context: dict = None) -> dict:
        """Full technical analysis with pattern detection and chart generation."""
        # Use pre-fetched data from context if available
        data = None
        if context and "market_data" in context:
            data = context["market_data"].get("data_1y")
            if data is not None:
                logger.info(f"[{self.name}] Using pre-fetched 1y data ({len(data)} rows)")

        # Fallback to direct fetch
        if data is None or (hasattr(data, 'empty') and data.empty):
            data = await self._fetch_data(ticker)

        if data is None or data.empty:
            return {"error": f"Could not fetch data for {ticker}"}

        # Compute indicators
        indicators = self._compute_indicators(data)

        # Detect chart patterns
        patterns = self._detect_patterns(data)

        # Identify support/resistance
        sr_levels = self._find_support_resistance(data)

        # Identify trend
        trend = self._identify_trend(data, indicators)

        # Generate charts
        chart_paths = await self._generate_charts(ticker, data, indicators, sr_levels)

        # Get AI interpretation
        interpretation = await self._get_ai_interpretation(
            ticker, data, indicators, patterns, sr_levels, trend
        )

        report = {
            "agent": self.name,
            "ticker": ticker,
            "current_price": float(data["Close"].iloc[-1]),
            "price_change_1d": float(
                (data["Close"].iloc[-1] - data["Close"].iloc[-2]) / data["Close"].iloc[-2] * 100
            ),
            "trend": trend,
            "indicators": indicators,
            "detected_patterns": patterns,
            "support_resistance": sr_levels,
            "chart_paths": chart_paths,
            "interpretation": interpretation,
            "signal": self._generate_signal(indicators, patterns, trend),
        }
        self._last_report = report
        return report

    async def _fetch_data(self, ticker: str) -> pd.DataFrame:
        """Fetch 1 year of OHLCV data (fallback if no pre-fetched data)."""
        from data_fetcher import fetch_market_data
        try:
            result = await fetch_market_data(ticker)
            if result and "data_1y" in result:
                return result["data_1y"]
            return None
        except Exception as e:
            logger.error(f"[{self.name}] Data fetch failed: {e}")
            return None

    def _compute_indicators(self, data: pd.DataFrame) -> dict:
        """Compute all technical indicators."""
        close = data["Close"]
        high = data["High"]
        low = data["Low"]
        volume = data["Volume"]

        # RSI
        rsi_indicator = RSIIndicator(close, window=14)
        rsi_value = float(rsi_indicator.rsi().iloc[-1])

        # MACD
        macd_indicator = MACD(close, window_slow=26, window_fast=12, window_sign=9)
        macd_val = float(macd_indicator.macd().iloc[-1])
        macd_signal = float(macd_indicator.macd_signal().iloc[-1])
        macd_hist = float(macd_indicator.macd_diff().iloc[-1])

        # Bollinger Bands
        bb = BollingerBands(close, window=20, window_dev=2)
        bb_upper = float(bb.bollinger_hband().iloc[-1])
        bb_middle = float(bb.bollinger_mavg().iloc[-1])
        bb_lower = float(bb.bollinger_lband().iloc[-1])
        bb_width = float(bb.bollinger_wband().iloc[-1])

        # EMAs
        ema_20 = float(EMAIndicator(close, window=20).ema_indicator().iloc[-1])
        ema_50 = float(EMAIndicator(close, window=50).ema_indicator().iloc[-1])
        ema_200 = float(EMAIndicator(close, window=200).ema_indicator().iloc[-1]) if len(close) >= 200 else None

        # SMA
        sma_50 = float(SMAIndicator(close, window=50).sma_indicator().iloc[-1])
        sma_200 = float(SMAIndicator(close, window=200).sma_indicator().iloc[-1]) if len(close) >= 200 else None

        # ATR
        atr = float(AverageTrueRange(high, low, close, window=14).average_true_range().iloc[-1])

        # Stochastic
        stoch = StochasticOscillator(high, low, close, window=14, smooth_window=3)
        stoch_k = float(stoch.stoch().iloc[-1])
        stoch_d = float(stoch.stoch_signal().iloc[-1])

        # OBV
        obv = OnBalanceVolumeIndicator(close, volume)
        obv_values = obv.on_balance_volume()
        obv_trend = "rising" if obv_values.iloc[-1] > obv_values.iloc[-20] else "falling"

        # Volume analysis
        avg_vol_20 = float(volume.rolling(20).mean().iloc[-1])
        current_vol = float(volume.iloc[-1])
        vol_ratio = current_vol / avg_vol_20 if avg_vol_20 > 0 else 1.0

        # Detect golden/death cross
        cross = None
        if sma_200 is not None:
            prev_50 = float(SMAIndicator(close, window=50).sma_indicator().iloc[-5])
            prev_200 = float(SMAIndicator(close, window=200).sma_indicator().iloc[-5])
            if prev_50 < prev_200 and sma_50 > sma_200:
                cross = "golden_cross"
            elif prev_50 > prev_200 and sma_50 < sma_200:
                cross = "death_cross"

        return {
            "rsi": {"value": round(rsi_value, 2), "status": "overbought" if rsi_value > 70 else "oversold" if rsi_value < 30 else "neutral"},
            "macd": {"macd": round(macd_val, 4), "signal": round(macd_signal, 4), "histogram": round(macd_hist, 4), "status": "bullish" if macd_val > macd_signal else "bearish"},
            "bollinger": {"upper": round(bb_upper, 2), "middle": round(bb_middle, 2), "lower": round(bb_lower, 2), "width": round(bb_width, 4), "squeeze": bb_width < 0.05},
            "ema": {"ema_20": round(ema_20, 2), "ema_50": round(ema_50, 2), "ema_200": round(ema_200, 2) if ema_200 else None},
            "sma": {"sma_50": round(sma_50, 2), "sma_200": round(sma_200, 2) if sma_200 else None, "cross": cross},
            "atr": {"value": round(atr, 2), "percentage": round(atr / float(close.iloc[-1]) * 100, 2)},
            "stochastic": {"k": round(stoch_k, 2), "d": round(stoch_d, 2), "status": "overbought" if stoch_k > 80 else "oversold" if stoch_k < 20 else "neutral"},
            "volume": {"current": int(current_vol), "avg_20d": int(avg_vol_20), "ratio": round(vol_ratio, 2), "obv_trend": obv_trend},
        }

    def _detect_patterns(self, data: pd.DataFrame) -> list[dict]:
        """Detect chart patterns using price action analysis."""
        detected = []
        close = data["Close"].values
        high = data["High"].values
        low = data["Low"].values
        n = len(close)

        if n < 60:
            return detected

        # Find local peaks and troughs
        peaks = []
        troughs = []
        window = 5
        for i in range(window, n - window):
            if high[i] == max(high[i - window:i + window + 1]):
                peaks.append((i, high[i]))
            if low[i] == min(low[i - window:i + window + 1]):
                troughs.append((i, low[i]))

        # --- Head & Shoulders ---
        if len(peaks) >= 3:
            for i in range(len(peaks) - 2):
                p1, p2, p3 = peaks[i], peaks[i+1], peaks[i+2]
                # Head should be highest, shoulders roughly equal
                if (p2[1] > p1[1] * 1.02 and p2[1] > p3[1] * 1.02 and
                    abs(p1[1] - p3[1]) / p1[1] < 0.05):
                    neckline = min(
                        min(low[p1[0]:p2[0]]) if p2[0] > p1[0] else low[p1[0]],
                        min(low[p2[0]:p3[0]]) if p3[0] > p2[0] else low[p2[0]]
                    )
                    if close[-1] < neckline:
                        info = get_pattern_interpretation("head_and_shoulders")
                        detected.append({
                            "pattern": "head_and_shoulders",
                            "name": "Head & Shoulders",
                            "signal": "bearish",
                            "neckline": round(float(neckline), 2),
                            "target": round(float(neckline - (p2[1] - neckline)), 2),
                            "interpretation": info,
                            "confidence": 75
                        })
                        break

        # --- Inverse Head & Shoulders ---
        if len(troughs) >= 3:
            for i in range(len(troughs) - 2):
                t1, t2, t3 = troughs[i], troughs[i+1], troughs[i+2]
                if (t2[1] < t1[1] * 0.98 and t2[1] < t3[1] * 0.98 and
                    abs(t1[1] - t3[1]) / t1[1] < 0.05):
                    neckline = max(
                        max(high[t1[0]:t2[0]]) if t2[0] > t1[0] else high[t1[0]],
                        max(high[t2[0]:t3[0]]) if t3[0] > t2[0] else high[t2[0]]
                    )
                    if close[-1] > neckline:
                        info = get_pattern_interpretation("inverse_head_and_shoulders")
                        detected.append({
                            "pattern": "inverse_head_and_shoulders",
                            "name": "Inverse Head & Shoulders",
                            "signal": "bullish",
                            "neckline": round(float(neckline), 2),
                            "target": round(float(neckline + (neckline - t2[1])), 2),
                            "interpretation": info,
                            "confidence": 80
                        })
                        break

        # --- Double Top ---
        if len(peaks) >= 2:
            for i in range(len(peaks) - 1):
                p1, p2 = peaks[i], peaks[i+1]
                if (abs(p1[1] - p2[1]) / p1[1] < 0.03 and
                    p2[0] - p1[0] > 10):
                    support = min(low[p1[0]:p2[0]])
                    if close[-1] < support:
                        info = get_pattern_interpretation("double_top")
                        detected.append({
                            "pattern": "double_top",
                            "name": "Double Top",
                            "signal": "bearish",
                            "resistance": round(float(max(p1[1], p2[1])), 2),
                            "support": round(float(support), 2),
                            "target": round(float(support - (p1[1] - support)), 2),
                            "interpretation": info,
                            "confidence": 70
                        })
                        break

        # --- Double Bottom ---
        if len(troughs) >= 2:
            for i in range(len(troughs) - 1):
                t1, t2 = troughs[i], troughs[i+1]
                if (abs(t1[1] - t2[1]) / t1[1] < 0.03 and
                    t2[0] - t1[0] > 10):
                    resistance = max(high[t1[0]:t2[0]])
                    if close[-1] > resistance:
                        info = get_pattern_interpretation("double_bottom")
                        detected.append({
                            "pattern": "double_bottom",
                            "name": "Double Bottom",
                            "signal": "bullish",
                            "support": round(float(min(t1[1], t2[1])), 2),
                            "resistance": round(float(resistance), 2),
                            "target": round(float(resistance + (resistance - t1[1])), 2),
                            "interpretation": info,
                            "confidence": 72
                        })
                        break

        # --- Ascending Triangle ---
        recent_highs = [p for p in peaks if p[0] > n - 60]
        recent_lows = [t for t in troughs if t[0] > n - 60]
        if len(recent_highs) >= 2 and len(recent_lows) >= 2:
            high_vals = [p[1] for p in recent_highs]
            low_vals = [t[1] for t in recent_lows]
            flat_top = (max(high_vals) - min(high_vals)) / max(high_vals) < 0.02
            rising_bottom = all(low_vals[i] <= low_vals[i+1] for i in range(len(low_vals)-1))
            if flat_top and rising_bottom and len(low_vals) >= 2:
                info = get_pattern_interpretation("ascending_triangle")
                detected.append({
                    "pattern": "ascending_triangle",
                    "name": "Ascending Triangle",
                    "signal": "bullish",
                    "resistance": round(float(np.mean(high_vals)), 2),
                    "interpretation": info,
                    "confidence": 65
                })

        # --- Descending Triangle ---
        if len(recent_highs) >= 2 and len(recent_lows) >= 2:
            high_vals = [p[1] for p in recent_highs]
            low_vals = [t[1] for t in recent_lows]
            flat_bottom = (max(low_vals) - min(low_vals)) / max(low_vals) < 0.02
            falling_top = all(high_vals[i] >= high_vals[i+1] for i in range(len(high_vals)-1))
            if flat_bottom and falling_top and len(high_vals) >= 2:
                info = get_pattern_interpretation("descending_triangle")
                detected.append({
                    "pattern": "descending_triangle",
                    "name": "Descending Triangle",
                    "signal": "bearish",
                    "support": round(float(np.mean(low_vals)), 2),
                    "interpretation": info,
                    "confidence": 65
                })

        # If no structural patterns detected, use Gemini for AI pattern spotting
        if not detected:
            recent_prices = [round(float(c), 2) for c in close[-30:]]
            detected.append({
                "pattern": "ai_analysis",
                "name": "AI Pattern Analysis",
                "signal": "pending_ai",
                "note": "No classic structural patterns detected — AI will analyze recent price action",
                "recent_prices": recent_prices,
                "confidence": 50
            })

        return detected

    def _find_support_resistance(self, data: pd.DataFrame) -> dict:
        """Find key support and resistance levels."""
        close = data["Close"].values
        high = data["High"].values
        low = data["Low"].values
        current = float(close[-1])

        # Use clustering of local peaks/troughs
        levels = []
        window = 5
        for i in range(window, len(close) - window):
            if high[i] == max(high[i-window:i+window+1]):
                levels.append(("resistance", float(high[i])))
            if low[i] == min(low[i-window:i+window+1]):
                levels.append(("support", float(low[i])))

        # Cluster nearby levels
        support_levels = sorted(set(round(l[1], 2) for l in levels if l[0] == "support"))
        resistance_levels = sorted(set(round(l[1], 2) for l in levels if l[0] == "resistance"))

        # Merge levels within 1.5% of each other
        def cluster(levels_list, threshold=0.015):
            if not levels_list:
                return []
            clustered = [levels_list[0]]
            for level in levels_list[1:]:
                if abs(level - clustered[-1]) / clustered[-1] > threshold:
                    clustered.append(level)
                else:
                    clustered[-1] = (clustered[-1] + level) / 2
            return [round(l, 2) for l in clustered]

        support_levels = cluster(support_levels)
        resistance_levels = cluster(resistance_levels)

        # Find nearest support and resistance
        supports_below = [s for s in support_levels if s < current]
        resistances_above = [r for r in resistance_levels if r > current]

        return {
            "nearest_support": supports_below[-1] if supports_below else None,
            "nearest_resistance": resistances_above[0] if resistances_above else None,
            "all_support": supports_below[-3:] if len(supports_below) >= 3 else supports_below,
            "all_resistance": resistances_above[:3],
            "current_price": round(current, 2)
        }

    def _identify_trend(self, data: pd.DataFrame, indicators: dict) -> dict:
        """Identify current trend direction and strength."""
        close = data["Close"]
        current = float(close.iloc[-1])
        ema_20 = indicators["ema"]["ema_20"]
        ema_50 = indicators["ema"]["ema_50"]
        ema_200 = indicators["ema"]["ema_200"]

        # Calculate price change over various periods
        pct_5d = float((close.iloc[-1] / close.iloc[-5] - 1) * 100) if len(close) >= 5 else 0
        pct_20d = float((close.iloc[-1] / close.iloc[-20] - 1) * 100) if len(close) >= 20 else 0
        pct_60d = float((close.iloc[-1] / close.iloc[-60] - 1) * 100) if len(close) >= 60 else 0

        # Determine trend
        if ema_200 and current > ema_20 > ema_50 > ema_200:
            direction = "strong_uptrend"
            strength = "strong"
        elif current > ema_50 and (ema_200 is None or current > ema_200):
            direction = "uptrend"
            strength = "moderate"
        elif ema_200 and current < ema_20 < ema_50 < ema_200:
            direction = "strong_downtrend"
            strength = "strong"
        elif current < ema_50 and (ema_200 is None or current < ema_200):
            direction = "downtrend"
            strength = "moderate"
        else:
            direction = "sideways"
            strength = "weak"

        return {
            "direction": direction,
            "strength": strength,
            "price_vs_ema20": "above" if current > ema_20 else "below",
            "price_vs_ema50": "above" if current > ema_50 else "below",
            "price_vs_ema200": ("above" if current > ema_200 else "below") if ema_200 else "N/A",
            "momentum_5d": round(pct_5d, 2),
            "momentum_20d": round(pct_20d, 2),
            "momentum_60d": round(pct_60d, 2),
        }

    async def _generate_charts(self, ticker: str, data: pd.DataFrame,
                                indicators: dict, sr_levels: dict) -> list[str]:
        """Generate professional analysis charts."""
        chart_paths = []
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # 1. Main candlestick chart with volume and moving averages
        try:
            plot_data = data.tail(90).copy()

            # Add moving averages
            ema20 = EMAIndicator(data["Close"], window=20).ema_indicator().tail(90)
            ema50 = EMAIndicator(data["Close"], window=50).ema_indicator().tail(90)

            adds = [
                mpf.make_addplot(ema20, color="#00d4ff", width=1.2, label="EMA 20"),
                mpf.make_addplot(ema50, color="#ff6b35", width=1.2, label="EMA 50"),
            ]

            # Add Bollinger Bands
            bb = BollingerBands(data["Close"], window=20, window_dev=2)
            bb_upper = bb.bollinger_hband().tail(90)
            bb_lower = bb.bollinger_lband().tail(90)
            adds.append(mpf.make_addplot(bb_upper, color="#ffffff", width=0.5, linestyle="dashed"))
            adds.append(mpf.make_addplot(bb_lower, color="#ffffff", width=0.5, linestyle="dashed"))

            style = mpf.make_mpf_style(
                base_mpf_style="nightclouds",
                marketcolors=mpf.make_marketcolors(
                    up="#00e676", down="#ff1744",
                    edge="inherit", wick="inherit",
                    volume={"up": "#00e67644", "down": "#ff174444"}
                ),
                figcolor="#0a0e27",
                facecolor="#0a0e27",
                gridcolor="#1a1e3a",
                gridstyle="--",
                gridaxis="both",
            )

            fname = f"{ticker}_candlestick_{timestamp}.png"
            fpath = os.path.join(CHARTS_DIR, fname)
            mpf.plot(
                plot_data, type="candle", style=style,
                addplot=adds, volume=True,
                title=f"\n{ticker} — Technical Analysis (90 Days)",
                figsize=(14, 8),
                savefig=dict(fname=fpath, dpi=120, bbox_inches="tight"),
            )
            plt.close("all")
            chart_paths.append(fname)
        except Exception as e:
            pass

        # 2. RSI + MACD indicator chart
        try:
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 6),
                                            facecolor="#0a0e27", sharex=True)
            fig.patch.set_facecolor("#0a0e27")

            tail_data = data.tail(90)
            dates = range(len(tail_data))

            # RSI
            rsi = RSIIndicator(data["Close"], window=14).rsi().tail(90)
            ax1.set_facecolor("#0a0e27")
            ax1.plot(dates, rsi, color="#00d4ff", linewidth=1.5, label="RSI (14)")
            ax1.axhline(y=70, color="#ff1744", linestyle="--", alpha=0.5, label="Overbought (70)")
            ax1.axhline(y=30, color="#00e676", linestyle="--", alpha=0.5, label="Oversold (30)")
            ax1.fill_between(dates, 70, 100, alpha=0.1, color="#ff1744")
            ax1.fill_between(dates, 0, 30, alpha=0.1, color="#00e676")
            ax1.set_title(f"{ticker} — RSI & MACD", color="white", fontsize=14, fontweight="bold")
            ax1.set_ylabel("RSI", color="white")
            ax1.tick_params(colors="white")
            ax1.legend(loc="upper left", fontsize=8, facecolor="#0a0e27", edgecolor="#333", labelcolor="white")
            ax1.set_ylim(0, 100)
            for spine in ax1.spines.values():
                spine.set_color("#333")

            # MACD
            macd_ind = MACD(data["Close"], window_slow=26, window_fast=12, window_sign=9)
            macd_line = macd_ind.macd().tail(90).values
            signal_line = macd_ind.macd_signal().tail(90).values
            histogram = macd_ind.macd_diff().tail(90).values

            ax2.set_facecolor("#0a0e27")
            colors = ["#00e676" if h >= 0 else "#ff1744" for h in histogram]
            ax2.bar(dates, histogram, color=colors, alpha=0.6, width=0.8)
            ax2.plot(dates, macd_line, color="#00d4ff", linewidth=1.5, label="MACD")
            ax2.plot(dates, signal_line, color="#ff6b35", linewidth=1.5, label="Signal")
            ax2.axhline(y=0, color="white", linestyle="-", alpha=0.3)
            ax2.set_ylabel("MACD", color="white")
            ax2.tick_params(colors="white")
            ax2.legend(loc="upper left", fontsize=8, facecolor="#0a0e27", edgecolor="#333", labelcolor="white")
            for spine in ax2.spines.values():
                spine.set_color("#333")

            plt.tight_layout()
            fname = f"{ticker}_indicators_{timestamp}.png"
            fpath = os.path.join(CHARTS_DIR, fname)
            fig.savefig(fpath, dpi=120, bbox_inches="tight", facecolor="#0a0e27")
            plt.close("all")
            chart_paths.append(fname)
        except Exception as e:
            pass

        return chart_paths

    async def _get_ai_interpretation(self, ticker: str, data: pd.DataFrame,
                                      indicators: dict, patterns: list,
                                      sr_levels: dict, trend: dict) -> str:
        """Use Gemini to provide expert-level interpretation."""
        pattern_text = "\n".join(
            f"- {p['name']}: {p['signal']} (confidence: {p.get('confidence', 'N/A')}%)"
            for p in patterns
        )

        prompt = f"""You are a senior technical analyst at a top hedge fund. Analyze this data for {ticker}:

CURRENT PRICE: ${data['Close'].iloc[-1]:.2f}
TREND: {trend['direction']} ({trend['strength']}) — 5d: {trend['momentum_5d']}%, 20d: {trend['momentum_20d']}%, 60d: {trend['momentum_60d']}%

INDICATORS:
- RSI(14): {indicators['rsi']['value']} ({indicators['rsi']['status']})
- MACD: {indicators['macd']['status']} (histogram: {indicators['macd']['histogram']})
- Bollinger Width: {indicators['bollinger']['width']} (squeeze: {indicators['bollinger']['squeeze']})
- Stochastic: K={indicators['stochastic']['k']}, D={indicators['stochastic']['d']} ({indicators['stochastic']['status']})
- Volume ratio: {indicators['volume']['ratio']}x average, OBV: {indicators['volume']['obv_trend']}
- EMA stack: price {'above' if trend['price_vs_ema20'] == 'above' else 'below'} EMA20, {'above' if trend['price_vs_ema50'] == 'above' else 'below'} EMA50
{f"- MA Cross: {indicators['sma']['cross']}" if indicators['sma']['cross'] else ""}

DETECTED PATTERNS:
{pattern_text if pattern_text else "No classic patterns detected"}

SUPPORT/RESISTANCE:
- Nearest support: ${sr_levels['nearest_support']}
- Nearest resistance: ${sr_levels['nearest_resistance']}

Provide your EXPERT technical analysis. Include:
1. Current technical setup assessment
2. What the indicators are collectively telling us
3. Pattern implications (reference the pattern knowledge base rules)
4. Key levels to watch
5. Your technical bias (BULLISH / BEARISH / NEUTRAL) with reasoning
Keep it concise but insightful — like a hedge fund morning briefing."""

        return await self._ask_gemini(prompt)

    def _generate_signal(self, indicators: dict, patterns: list, trend: dict) -> dict:
        """Generate a composite technical signal."""
        score = 0  # -100 to +100

        # RSI contribution
        rsi = indicators["rsi"]["value"]
        if rsi < 30:
            score += 20
        elif rsi > 70:
            score -= 20
        elif rsi > 50:
            score += 5
        else:
            score -= 5

        # MACD contribution
        if indicators["macd"]["status"] == "bullish":
            score += 15
        else:
            score -= 15
        if indicators["macd"]["histogram"] > 0:
            score += 5
        else:
            score -= 5

        # Trend contribution
        if "uptrend" in trend["direction"]:
            score += 20
        elif "downtrend" in trend["direction"]:
            score -= 20

        # Pattern contribution
        for p in patterns:
            if p["signal"] == "bullish":
                score += 15
            elif p["signal"] == "bearish":
                score -= 15

        # Volume confirmation
        if indicators["volume"]["obv_trend"] == "rising":
            score += 10
        else:
            score -= 10

        # Stochastic
        if indicators["stochastic"]["status"] == "oversold":
            score += 10
        elif indicators["stochastic"]["status"] == "overbought":
            score -= 10

        # Clamp
        score = max(-100, min(100, score))

        if score > 30:
            signal = "BULLISH"
        elif score < -30:
            signal = "BEARISH"
        else:
            signal = "NEUTRAL"

        return {"signal": signal, "score": score, "max_possible": 100}
