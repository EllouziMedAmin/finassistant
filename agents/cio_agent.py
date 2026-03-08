"""
Chief Investment Officer (CIO) Agent — Final decision-maker that synthesizes
all agent reports and the debate transcript into actionable investment advice.
"""

import json
import logging
from agents.base_agent import BaseAgent

logger = logging.getLogger("finassistant")


class CIOAgent(BaseAgent):
    """The Chief Investment Officer — synthesizes all analysis into a final recommendation."""

    def __init__(self):
        super().__init__(
            name="Chief Investment Officer",
            role="🏛️ Chief Investment Officer",
            expertise=(
                "Portfolio strategy, investment committee leadership, risk-adjusted "
                "decision making, synthesis of technical/fundamental/macro/quant analysis, "
                "and generating actionable investment recommendations with clear rationale."
            )
        )

    async def analyze(self, ticker: str, context: dict = None) -> dict:
        """Generate final investment recommendation."""
        if not context:
            return {"error": "CIO requires context from other agents"}

        agent_reports = context.get("agent_reports", {})
        debate_result = context.get("debate_result", {})
        current_price = context.get("current_price", 0)

        # Generate the final investment thesis
        try:
            recommendation = await self._generate_recommendation(
                ticker, agent_reports, debate_result, current_price
            )
        except Exception as e:
            logger.warning(f"[CIO] Recommendation generation failed: {e}")
            # Build a basic recommendation from available data
            consensus = debate_result.get("consensus", "HOLD")
            recommendation = {
                "action": consensus if consensus in ("BUY", "SELL", "HOLD", "STRONG BUY", "STRONG SELL") else "HOLD",
                "confidence": 40,
                "executive_summary": (
                    f"Analysis for {ticker} completed with partial results. "
                    f"Debate consensus: {consensus}. "
                    f"Current price: ${current_price:.2f}. "
                    f"Review individual agent reports for detailed findings."
                ),
                "key_reasons": ["Based on available agent analysis"],
                "risks_to_watch": ["AI synthesis was limited — review agent reports directly"],
            }

        report = {
            "agent": self.name,
            "ticker": ticker,
            "recommendation": recommendation,
            "signal": {
                "signal": recommendation.get("action", "HOLD"),
                "score": recommendation.get("confidence", 50),
            }
        }
        self._last_report = report
        return report

    async def _generate_recommendation(self, ticker: str, reports: dict,
                                         debate: dict, current_price: float) -> dict:
        """Generate the final comprehensive recommendation."""
        # Build context from all agents
        agent_context = self._build_context(reports)
        debate_summary = self._summarize_debate(debate)

        prompt = f"""You are the Chief Investment Officer making the FINAL investment decision on {ticker}.
Current Price: ${current_price:.2f}

AGENT REPORTS SUMMARY:
{agent_context}

DEBATE OUTCOME:
{debate_summary}

Based on ALL the evidence, provide your FINAL recommendation as JSON:
{{
    "action": "STRONG BUY|BUY|HOLD|SELL|STRONG SELL",
    "confidence": 0-100,
    "entry_price": {{"ideal": X.XX, "max": X.XX}},
    "stop_loss": X.XX,
    "target_price": {{"conservative": X.XX, "base": X.XX, "optimistic": X.XX}},
    "time_horizon": "short-term (1-4 weeks) | medium-term (1-3 months) | long-term (3-12 months)",
    "risk_reward_ratio": "X:X",
    "position_size": "percentage of portfolio recommended (e.g., 2-5%)",
    "thesis": {{
        "bull_case": "2-3 sentence bull case",
        "bear_case": "2-3 sentence bear case",
        "base_case": "2-3 sentence most likely scenario"
    }},
    "key_reasons": [
        "Reason 1 with specific data",
        "Reason 2 with specific data",
        "Reason 3 with specific data",
        "Reason 4 with specific data",
        "Reason 5 with specific data"
    ],
    "risks_to_watch": [
        "Specific risk 1",
        "Specific risk 2",
        "Specific risk 3"
    ],
    "catalysts": [
        "Upcoming catalyst 1 with approximate date",
        "Upcoming catalyst 2"
    ],
    "resources": [
        {{"name": "resource name", "type": "SEC filing|earnings call|analyst report|news", "description": "why it's relevant"}},
        {{"name": "resource name", "type": "type", "description": "why"}}
    ],
    "executive_summary": "A 4-5 sentence executive summary that a busy investor can read in 30 seconds. Include the recommendation, confidence, key reason, and main risk."
}}

IMPORTANT:
- Be specific with numbers — no vague statements
- Reference findings from specific agents to justify your decision
- If agents disagree, explain WHY you sided with certain agents
- The confidence should reflect the debate consensus strength
- Price targets must be based on the technical and fundamental analysis provided"""

        result = await self._ask_gemini_json(prompt, temperature=0.2)

        # Ensure required fields
        if "action" not in result:
            result["action"] = "HOLD"
        if "confidence" not in result:
            result["confidence"] = 50
        if "executive_summary" not in result:
            result["executive_summary"] = f"Analysis complete for {ticker}. Review detailed findings above."

        return result

    def _build_context(self, reports: dict) -> str:
        """Build concise context from all agent reports."""
        sections = []

        for agent_name, report in reports.items():
            if not isinstance(report, dict):
                continue

            signal = report.get("signal", {})
            signal_str = signal.get("signal", "N/A") if isinstance(signal, dict) else str(signal)
            score = signal.get("score", "N/A") if isinstance(signal, dict) else ""

            lines = [f"**{agent_name}** — Signal: {signal_str} (score: {score})"]

            # Add key findings based on agent type
            if "indicators" in report:
                ind = report["indicators"]
                if isinstance(ind, dict):
                    rsi = ind.get("rsi", {})
                    macd = ind.get("macd", {})
                    lines.append(f"  RSI: {rsi.get('value', 'N/A')} ({rsi.get('status', '')})")
                    lines.append(f"  MACD: {macd.get('status', 'N/A')}")

            if "detected_patterns" in report:
                patterns = report["detected_patterns"]
                if isinstance(patterns, list):
                    for p in patterns[:2]:
                        if isinstance(p, dict):
                            lines.append(f"  Pattern: {p.get('name', 'N/A')} ({p.get('signal', '')})")

            if "trend" in report and isinstance(report["trend"], dict):
                lines.append(f"  Trend: {report['trend'].get('direction', 'N/A')}")

            if "monte_carlo" in report and isinstance(report["monte_carlo"], dict):
                mc = report["monte_carlo"]
                lines.append(f"  Monte Carlo: P(up)={mc.get('prob_above_current', 'N/A')}%, "
                           f"Median=${mc.get('median_price', 'N/A')}")

            if "statistics" in report and isinstance(report["statistics"], dict):
                st = report["statistics"]
                lines.append(f"  Sharpe: {st.get('sharpe_ratio', 'N/A')}, "
                           f"Vol: {st.get('annual_volatility', 'N/A')}%")

            if "risk_score" in report and isinstance(report["risk_score"], dict):
                rs = report["risk_score"]
                lines.append(f"  Risk Score: {rs.get('score', 'N/A')}/100 ({rs.get('level', 'N/A')})")

            if "var_analysis" in report and isinstance(report["var_analysis"], dict):
                var = report["var_analysis"].get("historical", {}).get("var_95", {})
                lines.append(f"  VaR 95%: {var.get('pct', 'N/A')}%")

            if "dcf_valuation" in report and isinstance(report["dcf_valuation"], dict):
                dcf = report["dcf_valuation"]
                lines.append(f"  DCF Intrinsic: ${dcf.get('intrinsic_value', 'N/A')}, "
                           f"Upside: {dcf.get('upside_potential', 'N/A')}%")

            if "ratios" in report and isinstance(report["ratios"], dict):
                r = report["ratios"]
                lines.append(f"  P/E: {r.get('pe_trailing', 'N/A')}, PEG: {r.get('peg_ratio', 'N/A')}")

            if "macro_analysis" in report and isinstance(report["macro_analysis"], dict):
                lines.append(f"  Macro verdict in detailed report")

            if "interpretation" in report:
                interp = str(report["interpretation"])[:200]
                lines.append(f"  Key insight: {interp}...")

            sections.append("\n".join(lines))

        return "\n\n".join(sections)

    def _summarize_debate(self, debate: dict) -> str:
        """Summarize debate results."""
        if not debate:
            return "No debate conducted"

        voting = debate.get("voting", {})
        consensus = voting.get("consensus", "UNKNOWN")
        bullish = voting.get("bullish", 0)
        bearish = voting.get("bearish", 0)
        neutral = voting.get("neutral", 0)
        agreement = voting.get("agreement_level", "unknown")

        summary = (
            f"VOTE: {bullish} Bullish, {bearish} Bearish, {neutral} Neutral\n"
            f"CONSENSUS: {consensus} (agreement: {agreement})\n"
        )

        # Add key debate points
        transcript = debate.get("transcript", [])
        if transcript and len(transcript) >= 3:
            final_round = transcript[-1].get("statements", [])
            if isinstance(final_round, list):
                for item in final_round:
                    if isinstance(item, dict):
                        summary += (
                            f"  {item.get('emoji', '')} {item.get('agent', 'Agent')}: "
                            f"{item.get('final_stance', item.get('stance', 'N/A'))} "
                            f"(confidence: {item.get('confidence', 'N/A')}%) — "
                            f"{item.get('statement', '')[:100]}...\n"
                        )

        return summary
