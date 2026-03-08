"""
Chart Pattern Encyclopedia — Complete reference for 14 classic chart patterns.
Each pattern includes: definition, type (reversal/continuation), signal (bullish/bearish),
entry/exit rules, historical success rates, volume confirmation, and real-world examples.
"""

CHART_PATTERNS = {
    "head_and_shoulders": {
        "name": "Head & Shoulders",
        "type": "reversal",
        "signal": "bearish",
        "description": (
            "A topping pattern with three peaks: the middle peak (head) is the highest, "
            "flanked by two lower peaks (shoulders). The neckline connects the two troughs. "
            "A break below the neckline confirms the pattern."
        ),
        "success_rate": 83,
        "entry_rules": {
            "trigger": "Price closes below the neckline with above-average volume",
            "entry": "Short on neckline break or on retest of neckline as resistance",
            "stop_loss": "Above the right shoulder",
            "target": "Neckline minus the distance from head to neckline"
        },
        "volume_confirmation": (
            "Volume typically decreases from left shoulder to head to right shoulder. "
            "Volume spike on neckline break confirms the pattern. "
            "Pattern is MORE reliable with declining volume on right shoulder."
        ),
        "failure_scenario": (
            "If price bounces back above the neckline quickly with strong volume, "
            "the pattern has failed — often leads to aggressive upside move (bear trap)."
        ),
        "famous_example": "Bitcoin May 2021 — H&S on daily chart at $58K, dropped to $30K",
        "timeframe_reliability": {"daily": "high", "4h": "medium", "1h": "low"}
    },
    "inverse_head_and_shoulders": {
        "name": "Inverse Head & Shoulders",
        "type": "reversal",
        "signal": "bullish",
        "description": (
            "A bottoming pattern — mirror of Head & Shoulders. Three troughs with the "
            "middle trough (head) being the lowest, flanked by two higher troughs (shoulders). "
            "Break above the neckline confirms."
        ),
        "success_rate": 89,
        "entry_rules": {
            "trigger": "Price closes above the neckline with strong volume",
            "entry": "Long on neckline break or retest of neckline as support",
            "stop_loss": "Below the right shoulder",
            "target": "Neckline plus the distance from neckline to head"
        },
        "volume_confirmation": (
            "Volume should increase on the breakout above the neckline. "
            "Ideally, volume on right shoulder is higher than left shoulder."
        ),
        "failure_scenario": "Price falls back below neckline — wait for retest before concluding failure.",
        "famous_example": "S&P 500 March 2009 — Inverse H&S marked the bottom of the financial crisis",
        "timeframe_reliability": {"daily": "high", "4h": "medium", "1h": "low"}
    },
    "double_top": {
        "name": "Double Top",
        "type": "reversal",
        "signal": "bearish",
        "description": (
            "Two consecutive peaks at roughly the same price level, separated by a trough. "
            "The pattern is confirmed when price breaks below the support level (the trough). "
            "Indicates buyers failed to push through resistance twice."
        ),
        "success_rate": 78,
        "entry_rules": {
            "trigger": "Price closes below the support (trough) level",
            "entry": "Short on support break or on retest of broken support as resistance",
            "stop_loss": "Above the higher of the two peaks",
            "target": "Support level minus the height of the pattern"
        },
        "volume_confirmation": (
            "Volume is usually higher on the first top than the second top. "
            "Volume spike on the breakdown confirms the pattern."
        ),
        "failure_scenario": "If price breaks above both peaks, it becomes a strong continuation signal.",
        "famous_example": "NASDAQ 2000 — Double top at 5000 level, followed by dot-com crash",
        "timeframe_reliability": {"daily": "high", "4h": "medium", "1h": "low"}
    },
    "double_bottom": {
        "name": "Double Bottom",
        "type": "reversal",
        "signal": "bullish",
        "description": (
            "Two consecutive troughs at roughly the same price level, separated by a peak. "
            "Confirmed when price breaks above the resistance (the peak between the bottoms). "
            "Indicates sellers failed to push below support twice."
        ),
        "success_rate": 78,
        "entry_rules": {
            "trigger": "Price closes above the resistance (peak) with volume confirmation",
            "entry": "Long on resistance break or on retest as new support",
            "stop_loss": "Below the lower of the two bottoms",
            "target": "Resistance plus the height of the pattern"
        },
        "volume_confirmation": (
            "Second bottom should have lower volume than first (selling exhaustion). "
            "Volume spike on breakout confirms."
        ),
        "failure_scenario": "If price makes a third bottom (becomes triple bottom) or breaks support.",
        "famous_example": "Apple 2016 — Double bottom at $90, rally to $175 in 18 months",
        "timeframe_reliability": {"daily": "high", "4h": "medium", "1h": "low"}
    },
    "triple_top": {
        "name": "Triple Top",
        "type": "reversal",
        "signal": "bearish",
        "description": (
            "Three peaks at approximately the same level, showing very strong resistance. "
            "More reliable than double top because resistance was tested three times. "
            "Confirmed on break below the support connecting the two troughs."
        ),
        "success_rate": 85,
        "entry_rules": {
            "trigger": "Price closes below the support connecting the troughs",
            "entry": "Short on support break",
            "stop_loss": "Above the highest peak",
            "target": "Support minus pattern height"
        },
        "volume_confirmation": "Volume should decline with each successive peak. Spike on breakdown.",
        "failure_scenario": "Break above the triple resistance is a very strong bullish signal.",
        "famous_example": "Gold 2011-2013 — Triple top near $1,800, led to multi-year decline",
        "timeframe_reliability": {"daily": "high", "weekly": "very high", "4h": "medium"}
    },
    "triple_bottom": {
        "name": "Triple Bottom",
        "type": "reversal",
        "signal": "bullish",
        "description": (
            "Three troughs at approximately the same level, showing very strong support. "
            "More reliable than double bottom. Confirmed when price breaks above resistance."
        ),
        "success_rate": 85,
        "entry_rules": {
            "trigger": "Price closes above the resistance connecting the peaks",
            "entry": "Long on resistance break",
            "stop_loss": "Below the lowest trough",
            "target": "Resistance plus pattern height"
        },
        "volume_confirmation": "Volume should increase on breakout above resistance.",
        "failure_scenario": "If fourth test of support fails, expect strong breakdown.",
        "famous_example": "EUR/USD 2015-2017 — Triple bottom at 1.05, rallied to 1.25",
        "timeframe_reliability": {"daily": "high", "weekly": "very high", "4h": "medium"}
    },
    "ascending_triangle": {
        "name": "Ascending Triangle",
        "type": "continuation",
        "signal": "bullish",
        "description": (
            "Flat upper resistance line with rising lower trendline (higher lows). "
            "Buyers are becoming more aggressive, pushing lows higher towards resistance. "
            "Often resolves with upside breakout."
        ),
        "success_rate": 75,
        "entry_rules": {
            "trigger": "Price closes above the flat resistance with volume",
            "entry": "Long on breakout above resistance",
            "stop_loss": "Below the most recent higher low",
            "target": "Resistance plus the height of the triangle base"
        },
        "volume_confirmation": "Volume contracts during formation, expands on breakout.",
        "failure_scenario": "Breakdown below rising trendline — reverses to bearish signal.",
        "famous_example": "Tesla 2020 Q3 — Ascending triangle before breakout to $500+",
        "timeframe_reliability": {"daily": "high", "4h": "medium", "1h": "low"}
    },
    "descending_triangle": {
        "name": "Descending Triangle",
        "type": "continuation",
        "signal": "bearish",
        "description": (
            "Flat lower support line with declining upper trendline (lower highs). "
            "Sellers are becoming more aggressive. Often resolves with downside breakdown."
        ),
        "success_rate": 72,
        "entry_rules": {
            "trigger": "Price closes below the flat support with volume",
            "entry": "Short on breakdown below support",
            "stop_loss": "Above the most recent lower high",
            "target": "Support minus the height of the triangle base"
        },
        "volume_confirmation": "Volume contracts during formation, expands on breakdown.",
        "failure_scenario": "Breakout above declining trendline — strong bullish reversal.",
        "famous_example": "Bitcoin 2018 — Descending triangle at $6K, broke down to $3.2K",
        "timeframe_reliability": {"daily": "high", "4h": "medium", "1h": "low"}
    },
    "symmetrical_triangle": {
        "name": "Symmetrical Triangle",
        "type": "bilateral",
        "signal": "neutral (breakout direction determines)",
        "description": (
            "Converging trendlines — lower highs meeting higher lows. "
            "Market indecision — can break in either direction. "
            "Usually continues the prior trend (continuation bias 60-65%)."
        ),
        "success_rate": 70,
        "entry_rules": {
            "trigger": "Price closes outside either trendline with volume",
            "entry": "Trade in the direction of the breakout",
            "stop_loss": "On the opposite side of the triangle apex",
            "target": "Breakout point plus/minus the height of the triangle base"
        },
        "volume_confirmation": "Volume must contract during pattern, expand on breakout.",
        "failure_scenario": "False breakout — price re-enters the triangle. Wait for second break.",
        "famous_example": "Amazon 2019 — Symmetrical triangle, broke upward to new ATH",
        "timeframe_reliability": {"daily": "high", "4h": "medium", "1h": "low"}
    },
    "flag": {
        "name": "Flag",
        "type": "continuation",
        "signal": "continues prior trend",
        "description": (
            "A brief rectangular consolidation that slopes against the prevailing trend, "
            "preceded by a sharp move (the flagpole). Bull flags slope downward, "
            "bear flags slope upward. Brief pause before trend resumes."
        ),
        "success_rate": 67,
        "entry_rules": {
            "trigger": "Price breaks out of the flag channel in the direction of the flagpole",
            "entry": "Trade in flagpole direction on channel break",
            "stop_loss": "Below the flag channel (bull flag) or above (bear flag)",
            "target": "Breakout point plus the length of the flagpole"
        },
        "volume_confirmation": "High volume on flagpole, low volume during flag, high on breakout.",
        "failure_scenario": "Break in opposite direction of flagpole — reversal signal.",
        "famous_example": "Nvidia 2023 — Multiple bull flags during the AI rally",
        "timeframe_reliability": {"daily": "high", "4h": "high", "1h": "medium"}
    },
    "pennant": {
        "name": "Pennant",
        "type": "continuation",
        "signal": "continues prior trend",
        "description": (
            "Similar to a flag but with converging trendlines (small symmetrical triangle) "
            "after a sharp move. Brief consolidation before the trend resumes. "
            "Forms faster than traditional triangles."
        ),
        "success_rate": 66,
        "entry_rules": {
            "trigger": "Price breaks above/below the pennant in the flagpole direction",
            "entry": "Trade in flagpole direction on pennant break",
            "stop_loss": "On the opposite side of the pennant",
            "target": "Breakout point plus the length of the flagpole"
        },
        "volume_confirmation": "Sharp volume decrease during pennant, increase on breakout.",
        "failure_scenario": "Break against flagpole direction — treat as reversal.",
        "famous_example": "Bitcoin 2021 — Bull pennant before $40K to $64K rally",
        "timeframe_reliability": {"daily": "high", "4h": "high", "1h": "medium"}
    },
    "channel": {
        "name": "Channel (Ascending/Descending)",
        "type": "trend",
        "signal": "trend continuation while within channel",
        "description": (
            "Price oscillates between two parallel trendlines (support and resistance). "
            "Ascending channel: both lines slope upward (bullish). "
            "Descending channel: both slope downward (bearish). "
            "Trade within the channel; breakout signals new phase."
        ),
        "success_rate": 73,
        "entry_rules": {
            "trigger": "Buy at channel support, sell at channel resistance",
            "entry": "Long at lower trendline (ascending channel), short at upper (descending)",
            "stop_loss": "Below channel support (ascending) or above resistance (descending)",
            "target": "Opposite side of channel, or breakout target = channel width"
        },
        "volume_confirmation": "Volume increases at channel boundaries, decreases mid-channel.",
        "failure_scenario": "Break below ascending channel support = bearish reversal.",
        "famous_example": "S&P 500 2012-2015 — Ascending channel defined the bull market run",
        "timeframe_reliability": {"daily": "high", "weekly": "very high", "4h": "medium"}
    },
    "rectangle": {
        "name": "Rectangle",
        "type": "consolidation",
        "signal": "neutral (breakout direction determines)",
        "description": (
            "Price trades between horizontal support and resistance lines, "
            "forming a rectangular trading range. Market is accumulating or distributing. "
            "Can break in either direction."
        ),
        "success_rate": 70,
        "entry_rules": {
            "trigger": "Price closes outside the rectangle with strong volume",
            "entry": "Trade in the breakout direction",
            "stop_loss": "Inside the rectangle (midpoint)",
            "target": "Breakout point plus/minus the height of the rectangle"
        },
        "volume_confirmation": "Low volume during consolidation, high volume on breakout.",
        "failure_scenario": "False breakout — price quickly returns inside. Wait for retest.",
        "famous_example": "Microsoft 2014-2015 — Rectangle consolidation before cloud-driven rally",
        "timeframe_reliability": {"daily": "high", "4h": "medium", "1h": "low"}
    },
    "wedge": {
        "name": "Wedge (Rising/Falling)",
        "type": "reversal",
        "signal": "rising wedge = bearish, falling wedge = bullish",
        "description": (
            "Converging trendlines that both slope in the same direction. "
            "Rising wedge: both lines slope upward, but converge — bearish reversal. "
            "Falling wedge: both lines slope downward, but converge — bullish reversal. "
            "Counterintuitive: the slope direction is OPPOSITE to the signal."
        ),
        "success_rate": 72,
        "entry_rules": {
            "trigger": "Price breaks below the lower trendline (rising wedge) or above upper (falling wedge)",
            "entry": "Short on rising wedge breakdown; Long on falling wedge breakout",
            "stop_loss": "Above the most recent peak (rising) or below recent trough (falling)",
            "target": "Entry point plus/minus the height of the widest part of the wedge"
        },
        "volume_confirmation": "Volume should decline as the wedge progresses. Spike on breakout.",
        "failure_scenario": "Breakout in the same direction as the slope = continuation signal.",
        "famous_example": "Ethereum 2022 — Falling wedge from $3.5K, broke out upward in 2023",
        "timeframe_reliability": {"daily": "high", "4h": "medium", "1h": "low"}
    }
}


def get_pattern_info(pattern_key: str) -> dict | None:
    """Get full information for a specific pattern."""
    return CHART_PATTERNS.get(pattern_key)


def get_pattern_interpretation(pattern_key: str) -> str:
    """Get a human-readable interpretation of a detected pattern."""
    pattern = CHART_PATTERNS.get(pattern_key)
    if not pattern:
        return "Unknown pattern"

    rules = pattern["entry_rules"]
    return (
        f"📐 **{pattern['name']}** detected ({pattern['type']} pattern)\n"
        f"📊 Signal: {pattern['signal'].upper()}\n"
        f"📈 Historical success rate: {pattern['success_rate']}%\n\n"
        f"**What it means:** {pattern['description']}\n\n"
        f"**Entry Rules:**\n"
        f"  • Trigger: {rules['trigger']}\n"
        f"  • Entry: {rules['entry']}\n"
        f"  • Stop-Loss: {rules['stop_loss']}\n"
        f"  • Target: {rules['target']}\n\n"
        f"**Volume Confirmation:** {pattern['volume_confirmation']}\n\n"
        f"**⚠️ Failure Scenario:** {pattern['failure_scenario']}\n\n"
        f"**📚 Famous Example:** {pattern['famous_example']}"
    )


def get_all_patterns_summary() -> list[dict]:
    """Return summary of all patterns for reference."""
    return [
        {
            "key": key,
            "name": p["name"],
            "type": p["type"],
            "signal": p["signal"],
            "success_rate": p["success_rate"],
        }
        for key, p in CHART_PATTERNS.items()
    ]
