"""
Agent Orchestrator — Coordinates the 3-tier execution pipeline, runs agents
in parallel where possible, and manages the debate and CIO synthesis.

IMPORTANT: Market data is fetched ONCE via data_fetcher (direct HTTP) and
passed to agents via context. This avoids yfinance rate-limiting entirely.
"""

import asyncio
import time
import logging
from agents.technical_chartist import TechnicalChartistAgent
from agents.macro_strategist import MacroStrategistAgent
from agents.quant_analyst import QuantAnalystAgent
from agents.risk_sentinel import RiskSentinelAgent
from agents.fundamental_analyst import FundamentalAnalystAgent
from agents.social_sentiment_agent import SocialSentimentAgent
from agents.debate_room import DebateRoom
from agents.cio_agent import CIOAgent
from data_fetcher import fetch_market_data

logger = logging.getLogger("finassistant")


class AgentOrchestrator:
    """Orchestrates the 6-agent pipeline with parallel execution and debate."""

    def __init__(self):
        self.chartist = TechnicalChartistAgent()
        self.strategist = MacroStrategistAgent()
        self.quant = QuantAnalystAgent()
        self.risk = RiskSentinelAgent()
        self.fundamental = FundamentalAnalystAgent()
        self.social = SocialSentimentAgent()
        self.debate_room = DebateRoom()
        self.cio = CIOAgent()
        self.progress = {}

    async def run_full_analysis(self, ticker: str, progress_callback=None, report_callback=None) -> dict:
        """Run the complete multi-agent analysis pipeline."""
        start_time = time.time()
        ticker = ticker.upper()
        all_reports = {}
        all_chart_paths = []

        async def update_progress(stage: str, detail: str):
            self.progress = {"stage": stage, "detail": detail, "ticker": ticker}
            if progress_callback:
                await progress_callback(self.progress)

        async def emit_report(name: str, data: dict):
            if report_callback:
                await report_callback(name, data)

        # ==========================================
        # PRE-FETCH: Get all market data once (via direct HTTP, no yfinance)
        # ==========================================
        await update_progress("prefetch", f"🔍 Connecting to market feeds for {ticker}...")
        market_data = await fetch_market_data(ticker)

        if market_data is None:
            return {
                "ticker": ticker,
                "current_price": 0,
                "agent_reports": {
                    name: {"error": f"Could not fetch market data for {ticker}"}
                    for name in ["Technical Chartist", "Macro Strategist", "Quant Analyst",
                                 "Risk Sentinel", "Fundamental Analyst", "Social Sentiment"]
                },
                "debate": {"transcript": [], "voting": {"consensus": "NEUTRAL"}, "consensus": "NEUTRAL"},
                "recommendation": {
                    "action": "HOLD", "confidence": 0,
                    "executive_summary": f"Analysis failed: could not fetch market data for {ticker}.",
                },
                "chart_paths": [],
                "execution_time": round(time.time() - start_time, 1),
                "agents_count": 6,
            }

        # ==========================================
        # TIER 1: Data Specialists (parallel)
        # ==========================================
        await update_progress("tier1", "📊 Technical Chartist is scanning candlestick patterns and key support/resistance levels...")

        tier1_context = {"market_data": market_data}

        tier1_results = await asyncio.gather(
            self._run_agent("Technical Chartist", self.chartist, ticker, update_progress,
                          context=tier1_context),
            self._run_agent("Macro Strategist", self.strategist, ticker, update_progress,
                          context=tier1_context),
            self._run_agent("Quant Analyst", self.quant, ticker, update_progress,
                          context=tier1_context),
            return_exceptions=True
        )

        for name, result in zip(["Technical Chartist", "Macro Strategist", "Quant Analyst"], tier1_results):
            if isinstance(result, Exception):
                report = {"error": str(result), "signal": {"signal": "ERROR", "score": 0}}
                all_reports[name] = report
            else:
                all_reports[name] = result
                if isinstance(result, dict) and "chart_paths" in result:
                    all_chart_paths.extend(result["chart_paths"])
                report = result
            await emit_report(name, report)

        # ==========================================
        # TIER 2: Evaluators (parallel, with Tier 1 context)
        # ==========================================
        await asyncio.sleep(3)  # Cooldown to avoid Gemini rate limits
        await update_progress("tier2", "⚠️ Risk Sentinel is stress-testing your portfolio against historical crash scenarios...")

        tier2_context = {"tier1": all_reports, "market_data": market_data}

        tier2_results = await asyncio.gather(
            self._run_agent("Risk Sentinel", self.risk, ticker, update_progress,
                          context=tier2_context),
            self._run_agent("Fundamental Analyst", self.fundamental, ticker, update_progress,
                          context=tier2_context),
            self._run_agent("Social Sentiment", self.social, ticker, update_progress,
                          context=tier2_context),
            return_exceptions=True
        )

        for name, result in zip(["Risk Sentinel", "Fundamental Analyst", "Social Sentiment"], tier2_results):
            if isinstance(result, Exception):
                report = {"error": str(result), "signal": {"signal": "ERROR", "score": 0}}
                all_reports[name] = report
            else:
                all_reports[name] = result
                if isinstance(result, dict) and "chart_paths" in result:
                    all_chart_paths.extend(result["chart_paths"])
                report = result
            await emit_report(name, report)

        # ==========================================
        # TIER 2.5: Agent Debate
        # ==========================================
        await asyncio.sleep(3)  # Cooldown to avoid Gemini rate limits
        await update_progress("debate", "🗣️ Agents are now debating — bulls vs bears in a live argument...")

        try:
            debate_result = await self.debate_room.conduct_debate(all_reports, ticker)
        except Exception as e:
            logger.error(f"Debate failed: {e}")
            debate_result = {
                "transcript": [],
                "voting": {"consensus": "NEUTRAL", "bullish": 0, "bearish": 0, "neutral": 5},
                "consensus": "NEUTRAL"
            }

        # ==========================================
        # TIER 3: CIO Final Recommendation
        # ==========================================
        await asyncio.sleep(3)  # Cooldown to avoid Gemini rate limits
        await update_progress("cio", "🏛️ The CIO is reviewing all evidence and writing the final verdict...")

        # Get current price from chartist report
        current_price = 0
        chartist_report = all_reports.get("Technical Chartist", {})
        if isinstance(chartist_report, dict):
            current_price = chartist_report.get("current_price", 0)

        try:
            cio_result = await self.cio.analyze(ticker, context={
                "agent_reports": all_reports,
                "debate_result": debate_result,
                "current_price": current_price,
            })
        except Exception as e:
            logger.error(f"CIO failed: {e}")
            cio_result = {
                "recommendation": {
                    "action": "HOLD",
                    "confidence": 30,
                    "executive_summary": f"Analysis partially completed for {ticker}. Some agents encountered errors.",
                }
            }

        elapsed = round(time.time() - start_time, 1)

        await update_progress("complete", f"Analysis complete in {elapsed}s")

        return {
            "ticker": ticker,
            "current_price": current_price,
            "agent_reports": all_reports,
            "debate": debate_result,
            "recommendation": cio_result.get("recommendation", {}),
            "chart_paths": all_chart_paths,
            "execution_time": elapsed,
            "agents_count": 7,
        }

    async def _run_agent(self, name: str, agent, ticker: str,
                          progress_callback, context: dict = None) -> dict:
        """Run a single agent with error handling."""
        try:
            logger.info(f"[{name}] Starting analysis for {ticker}")
            result = await agent.analyze(ticker, context)
            logger.info(f"[{name}] Completed analysis for {ticker}")
            return result
        except Exception as e:
            logger.error(f"[{name}] Failed: {e}")
            raise
