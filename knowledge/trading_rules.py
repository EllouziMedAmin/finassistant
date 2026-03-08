"""
Trading Rules Knowledge Base — Expert heuristics for candlestick patterns,
indicator interpretation, volume-price rules, and risk management.
"""

CANDLESTICK_PATTERNS = {
    "doji": {
        "name": "Doji",
        "signal": "indecision",
        "description": "Open and close nearly equal. Market indecision — potential reversal when appearing after a strong trend.",
        "bullish_context": "After a downtrend = potential reversal upward",
        "bearish_context": "After an uptrend = potential reversal downward",
        "confirmation": "Wait for the next candle to confirm direction"
    },
    "hammer": {
        "name": "Hammer",
        "signal": "bullish reversal",
        "description": "Small body at top, long lower shadow (2x+ body). Buyers rejected the selling pressure.",
        "confirmation": "Next candle should close above hammer's body",
        "reliability": "Best after a significant downtrend"
    },
    "shooting_star": {
        "name": "Shooting Star",
        "signal": "bearish reversal",
        "description": "Small body at bottom, long upper shadow. Sellers rejected the buying attempt.",
        "confirmation": "Next candle should close below shooting star's body",
        "reliability": "Best after a significant uptrend"
    },
    "engulfing_bullish": {
        "name": "Bullish Engulfing",
        "signal": "bullish reversal",
        "description": "Large green candle completely engulfs the previous red candle. Strong buying pressure.",
        "reliability": "Very reliable at support levels with high volume"
    },
    "engulfing_bearish": {
        "name": "Bearish Engulfing",
        "signal": "bearish reversal",
        "description": "Large red candle completely engulfs the previous green candle. Strong selling pressure.",
        "reliability": "Very reliable at resistance levels with high volume"
    },
    "morning_star": {
        "name": "Morning Star",
        "signal": "bullish reversal",
        "description": "Three-candle pattern: large red, small body (gap down), large green (gap up). Strong reversal.",
        "reliability": "One of the most reliable bullish reversal patterns"
    },
    "evening_star": {
        "name": "Evening Star",
        "signal": "bearish reversal",
        "description": "Three-candle pattern: large green, small body (gap up), large red (gap down). Strong reversal.",
        "reliability": "One of the most reliable bearish reversal patterns"
    },
    "three_white_soldiers": {
        "name": "Three White Soldiers",
        "signal": "strong bullish",
        "description": "Three consecutive large green candles with progressively higher closes. Strong buying momentum.",
        "warning": "If appearing after extended rally, could signal exhaustion"
    },
    "three_black_crows": {
        "name": "Three Black Crows",
        "signal": "strong bearish",
        "description": "Three consecutive large red candles with progressively lower closes. Strong selling momentum.",
        "warning": "If appearing after extended decline, could signal exhaustion"
    }
}

INDICATOR_RULES = {
    "rsi": {
        "name": "Relative Strength Index (RSI)",
        "overbought": "RSI > 70 — overbought territory, potential pullback",
        "oversold": "RSI < 30 — oversold territory, potential bounce",
        "bullish_divergence": "Price makes lower low but RSI makes higher low — bullish reversal signal",
        "bearish_divergence": "Price makes higher high but RSI makes lower high — bearish reversal signal",
        "centerline_cross": "RSI crossing above 50 = bullish momentum shift; below 50 = bearish",
        "best_use": "Most reliable on daily timeframe. Divergences are the strongest signals."
    },
    "macd": {
        "name": "MACD (Moving Average Convergence Divergence)",
        "bullish_cross": "MACD line crosses above signal line — buy signal",
        "bearish_cross": "MACD line crosses below signal line — sell signal",
        "histogram": "Growing histogram = strengthening momentum; shrinking = weakening",
        "zero_line": "MACD crossing above zero = bullish trend; below zero = bearish trend",
        "divergence": "Price diverging from MACD direction is a strong reversal signal",
        "best_use": "Best for trend-following. Combine with RSI for confirmation."
    },
    "bollinger_bands": {
        "name": "Bollinger Bands",
        "squeeze": "Bands narrowing = low volatility, big move coming (direction uncertain)",
        "upper_touch": "Price touching upper band = not automatic sell; in uptrend, it rides the upper band",
        "lower_touch": "Price touching lower band = not automatic buy; in downtrend, it rides the lower band",
        "mean_reversion": "Price returning to middle band (20 SMA) after touching extremes",
        "bandwidth": "Bandwidth expanding = trend strengthening; contracting = consolidation",
        "best_use": "Best for identifying volatility cycles and mean reversion opportunities."
    },
    "moving_averages": {
        "name": "Moving Averages (SMA/EMA)",
        "golden_cross": "50 MA crosses above 200 MA — long-term bullish signal",
        "death_cross": "50 MA crosses below 200 MA — long-term bearish signal",
        "ema_20": "Short-term trend direction, acts as dynamic support/resistance",
        "ema_50": "Medium-term trend direction",
        "ema_200": "Long-term trend direction — institutional benchmark",
        "stacking": "Multiple MAs stacking in order (20>50>200) = strong trend",
        "best_use": "Use EMAs for shorter timeframes, SMAs for longer. 200 EMA is king."
    },
    "volume": {
        "name": "Volume Analysis",
        "price_up_volume_up": "Healthy uptrend confirmation — buyers are committed",
        "price_up_volume_down": "Warning — rally lacks conviction, potential reversal",
        "price_down_volume_up": "Strong selling pressure — trend likely to continue down",
        "price_down_volume_down": "Selling exhaustion — potential bottom forming",
        "volume_spike": "Sudden volume spike often marks climax (top or bottom)",
        "obv_trend": "On-Balance Volume (OBV) trending with price confirms trend; divergence warns of reversal",
        "best_use": "Volume is the most honest indicator — it cannot be faked."
    }
}

RISK_MANAGEMENT_RULES = {
    "position_sizing": {
        "rule_2_percent": "Never risk more than 2% of portfolio on a single trade",
        "kelly_criterion": "Optimal position size = (win_rate × avg_win - loss_rate × avg_loss) / avg_win",
        "scaling": "Scale into positions (1/3 at a time) rather than going all-in"
    },
    "stop_loss": {
        "atr_based": "Place stop-loss 1.5-2x ATR below entry for long positions",
        "support_based": "Place stop just below the nearest significant support level",
        "trailing": "Use trailing stop of 2x ATR in trending markets to lock in profits",
        "max_loss": "Never move stop-loss further away from entry — only closer"
    },
    "take_profit": {
        "risk_reward": "Minimum 1:2 risk-reward ratio (risk $1 to make $2)",
        "partial_profit": "Take 50% profit at 1:1, move stop to breakeven, let rest run",
        "resistance_target": "Set target at next significant resistance level"
    },
    "general_rules": {
        "trend_following": "Never fight the trend — trade with the 200 EMA direction",
        "confirmation": "Always wait for confirmation before entering — no chasing",
        "correlation": "Don't hold multiple highly correlated positions (e.g., 5 tech stocks)",
        "news_trading": "Avoid entering before major news events (earnings, FOMC, CPI)"
    }
}


def get_indicator_interpretation(indicator: str, condition: str) -> str:
    """Get human-readable interpretation for an indicator condition."""
    rules = INDICATOR_RULES.get(indicator, {})
    return rules.get(condition, f"No specific rule for {indicator} - {condition}")


def get_candlestick_info(pattern: str) -> dict | None:
    """Get information about a candlestick pattern."""
    return CANDLESTICK_PATTERNS.get(pattern)


def get_risk_rules() -> dict:
    """Get all risk management rules."""
    return RISK_MANAGEMENT_RULES
