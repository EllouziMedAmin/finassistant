"""
Macro-Economic Strategist Agent — Expert-level news and macro analysis.
Goes far beyond sentiment: evaluates geopolitical risk, sector impact, Fed policy,
earnings implications, and competitive landscape using Gemini with Google Search grounding.
"""

from agents.base_agent import BaseAgent


class MacroStrategistAgent(BaseAgent):
    """Expert in macro-economic analysis, geopolitical risk, and news interpretation."""

    def __init__(self):
        super().__init__(
            name="Macro-Economic Strategist",
            role="📰 Chief Macro Strategist",
            expertise=(
                "Expert-level financial news interpretation, geopolitical risk assessment, "
                "Fed/ECB policy impact analysis, sector rotation signals, earnings analysis, "
                "and competitive landscape shifts."
            )
        )

    async def analyze(self, ticker: str, context: dict = None) -> dict:
        """Perform deep macro-economic and news analysis."""

        # Phase 1: Gather latest news via Google Search grounding
        news_data = await self._gather_news(ticker)

        # Phase 2: Deep macro analysis with expert interpretation
        macro_analysis = await self._deep_macro_analysis(ticker, news_data)

        # Phase 3: Sector and competitive analysis
        sector_analysis = await self._sector_analysis(ticker)

        report = {
            "agent": self.name,
            "ticker": ticker,
            "news_items": news_data,
            "macro_analysis": macro_analysis,
            "sector_analysis": sector_analysis,
            "signal": self._extract_signal(macro_analysis),
        }
        self._last_report = report
        return report

    async def _gather_news(self, ticker: str) -> list:
        """Gather and analyze latest financial news using Gemini with Google Search."""
        prompt = f"""Search for the latest financial news about {ticker} stock in the last 7 days.

For each news item, provide the following as a JSON array:
[
    {{
        "headline": "exact headline",
        "source": "publication name",
        "date": "YYYY-MM-DD",
        "summary": "2-3 sentence summary",
        "impact_score": 1-10,
        "impact_type": "positive|negative|neutral",
        "category": "earnings|regulation|product|macro|competition|insider|legal|other",
        "affected_sectors": ["sector1", "sector2"],
        "market_implication": "brief expert interpretation of why this matters"
    }}
]

Find at least 5-8 relevant news items. Be thorough — check financial news, SEC filings, analyst reports, and major business publications. Rate impact_score based on how much this could move the stock price (1=negligible, 10=massive)."""

        result = await self._ask_gemini_with_search(prompt)

        # Try to parse as JSON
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
            news_items = json.loads(text)
            if isinstance(news_items, list):
                return news_items
        except Exception:
            pass

        return [{"headline": "News analysis completed", "raw_analysis": result, "impact_score": 5}]

    async def _deep_macro_analysis(self, ticker: str, news_data: list) -> dict:
        """Expert-level macro analysis — like a Wall Street strategist."""
        news_summary = "\n".join(
            f"- [{n.get('impact_type', 'neutral').upper()}] {n.get('headline', 'N/A')} "
            f"(impact: {n.get('impact_score', 'N/A')}/10)"
            for n in news_data[:10]
        )

        prompt = f"""You are the Chief Macro Strategist at Goldman Sachs. Analyze {ticker} from a macro perspective.

RECENT NEWS:
{news_summary}

Provide a comprehensive macro analysis covering:

1. **GEOPOLITICAL RISK ASSESSMENT**
   - How do current geopolitical events (trade wars, sanctions, conflicts) affect this stock?
   - Country-specific risks for the company's operations and supply chain
   - Regulatory risk in key markets

2. **MONETARY POLICY IMPACT**
   - Current Fed/ECB stance and implications for this stock
   - Interest rate sensitivity (growth stock vs value stock)
   - Liquidity conditions and credit market health

3. **SECTOR ROTATION ANALYSIS**
   - Is money flowing INTO or OUT of this stock's sector?
   - Where are we in the business cycle? (early/mid/late expansion, contraction)
   - Relative strength vs broader market

4. **EARNINGS QUALITY & GUIDANCE**
   - Recent earnings surprise (beat/miss/in-line)
   - Forward guidance tone
   - Revenue quality (recurring vs one-time)

5. **COMPETITIVE LANDSCAPE SHIFTS**
   - Major competitive threats or advantages emerging
   - Market share trends
   - Disruptive forces

6. **MACRO VERDICT**
   - Overall macro bias: FAVORABLE / UNFAVORABLE / MIXED
   - Confidence: HIGH / MEDIUM / LOW
   - Key catalysts to watch (with dates if possible)
   - Biggest macro risk to the investment thesis

Respond as JSON with these 6 sections as keys."""

        return await self._ask_gemini_json(prompt)

    async def _sector_analysis(self, ticker: str) -> dict:
        """Analyze sector trends and relative positioning."""
        prompt = f"""For {ticker}, provide a brief sector analysis as JSON:
{{
    "sector": "sector name",
    "industry": "specific industry",
    "sector_trend": "bullish|bearish|neutral",
    "sector_momentum": "description of current sector momentum",
    "peer_comparison": "how this company compares to sector peers",
    "sector_etf": "relevant sector ETF ticker (e.g., XLK for tech)",
    "sector_headwinds": ["list of sector headwinds"],
    "sector_tailwinds": ["list of sector tailwinds"]
}}"""
        return await self._ask_gemini_json(prompt)

    def _extract_signal(self, macro_analysis: dict) -> dict:
        """Extract a signal from the macro analysis."""
        verdict = macro_analysis.get("MACRO VERDICT", macro_analysis.get("macro_verdict", {}))

        if isinstance(verdict, dict):
            bias = verdict.get("Overall macro bias", verdict.get("overall_macro_bias", "MIXED"))
        elif isinstance(verdict, str):
            bias = verdict
        else:
            bias = "MIXED"

        bias_str = str(bias).upper()
        if "FAVORABLE" in bias_str:
            signal = "BULLISH"
            score = 60
        elif "UNFAVORABLE" in bias_str:
            signal = "BEARISH"
            score = -60
        else:
            signal = "NEUTRAL"
            score = 0

        return {"signal": signal, "score": score, "source": "macro_analysis"}
