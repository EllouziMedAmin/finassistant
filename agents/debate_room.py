"""
Debate Room — Multi-round inter-agent discussion mechanism.
Agents share findings, challenge each other's conclusions, and build consensus.
The debate transcript is shown in the dashboard for full transparency.
"""

import json
import asyncio
import logging
import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

logger = logging.getLogger("finassistant")


class DebateRoom:
    """Orchestrates multi-round debates between agents."""

    def __init__(self):
        self.model = genai.GenerativeModel("gemini-3-flash-preview")
        self.transcript = []

    async def _call_gemini(self, prompt: str, temperature: float = 0.4) -> str:
        """Async Gemini call with retry and backoff."""
        max_retries = 4
        for attempt in range(max_retries):
            try:
                response = await asyncio.to_thread(
                    self.model.generate_content,
                    prompt,
                    generation_config=genai.GenerationConfig(
                        temperature=temperature,
                        max_output_tokens=2048,
                    )
                )
                return response.text
            except Exception as e:
                err_str = str(e).lower()
                is_rate_limit = "rate" in err_str or "429" in err_str or "too many" in err_str
                wait = (2 ** attempt) * (3 if is_rate_limit else 1)
                logger.warning(f"[DebateRoom] Gemini call failed (attempt {attempt+1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(wait)
                else:
                    return '[]'
        return '[]'

    async def conduct_debate(self, agent_reports: dict, ticker: str) -> dict:
        """Run a structured multi-round debate between agents.

        Args:
            agent_reports: dict mapping agent names to their report dicts
            ticker: the stock ticker being analyzed

        Returns:
            dict with debate transcript, consensus, and voting results
        """
        self.transcript = []

        # Round 1: Each agent presents their key findings
        round1 = await self._round_present_findings(agent_reports, ticker)
        self.transcript.append({"round": 1, "title": "Opening Statements", "statements": round1})

        await asyncio.sleep(2)  # Cooldown between rounds

        # Round 2: Agents challenge and respond to each other
        round2 = await self._round_challenge(agent_reports, round1, ticker)
        self.transcript.append({"round": 2, "title": "Challenge & Defend", "statements": round2})

        await asyncio.sleep(2)  # Cooldown between rounds

        # Round 3: Final positions and voting
        round3 = await self._round_final_verdict(agent_reports, round1, round2, ticker)
        self.transcript.append({"round": 3, "title": "Final Verdicts", "statements": round3})

        # Tally votes
        voting = self._tally_votes(round3)

        return {
            "ticker": ticker,
            "transcript": self.transcript,
            "voting": voting,
            "consensus": voting["consensus"],
            "num_rounds": 3,
        }

    async def _round_present_findings(self, reports: dict, ticker: str) -> list:
        """Round 1: Each agent presents their key findings and stance."""
        summaries = self._build_report_summaries(reports)

        prompt = f"""You are simulating a debate between 5 expert financial analysts about {ticker}.
Based on their ACTUAL analysis results below, write each agent's opening statement.

AGENT REPORTS:
{summaries}

For each of the 5 agents, write a 2-3 sentence opening statement presenting their key finding and initial stance (BULLISH/BEARISH/NEUTRAL).

Each agent should speak in character:
- 📊 Technical Chartist: Focus on chart patterns, indicators, price action
- 📰 Macro Strategist: Focus on news, macro events, sector trends
- 🔢 Quant Analyst: Focus on statistics, probabilities, risk-adjusted returns
- ⚠️ Risk Sentinel: Focus on risks, VaR, stress scenarios, warnings
- 📋 Fundamental Analyst: Focus on valuation, earnings, balance sheet

Return as JSON array:
[
  {{"agent": "Technical Chartist", "emoji": "📊", "stance": "BULLISH|BEARISH|NEUTRAL", "statement": "..."}},
  ...
]"""

        text = await self._call_gemini(prompt, temperature=0.4)
        return self._parse_json_response(text)

    async def _round_challenge(self, reports: dict, round1: list, ticker: str) -> list:
        """Round 2: Agents challenge each other's positions."""
        r1_text = json.dumps(round1, indent=2) if isinstance(round1, list) else str(round1)
        summaries = self._build_report_summaries(reports)

        prompt = f"""Continuing the debate about {ticker}. Round 1 statements were:
{r1_text}

DATA BACKING:
{summaries}

Now simulate Round 2 — CHALLENGE & DEFEND. Each agent should:
1. Challenge another agent's position with specific data
2. Defend their own position when challenged
3. Acknowledge valid points from others

Rules:
- The Risk Sentinel should challenge the most bullish agent
- The Technical Chartist should respond to any criticism of patterns
- The Macro Strategist should bring up news that others haven't considered
- The Quant should cite specific numbers to support/refute claims
- The Fundamental Analyst should bring up valuation arguments

Return as JSON array, each with 2-4 exchange statements:
[
  {{"agent": "Risk Sentinel", "emoji": "⚠️", "target": "Technical Chartist", "type": "challenge", "statement": "I challenge your bullish pattern call because..."}},
  {{"agent": "Technical Chartist", "emoji": "📊", "target": "Risk Sentinel", "type": "defend", "statement": "Fair point, but the RSI divergence..."}},
  ...
]"""

        text = await self._call_gemini(prompt, temperature=0.5)
        return self._parse_json_response(text)

    async def _round_final_verdict(self, reports: dict, round1: list,
                                    round2: list, ticker: str) -> list:
        """Round 3: Final positions after considering all arguments."""
        r1_text = json.dumps(round1, indent=2) if isinstance(round1, list) else str(round1)
        r2_text = json.dumps(round2, indent=2) if isinstance(round2, list) else str(round2)

        prompt = f"""Final round of the debate about {ticker}.

Round 1 (Opening): {r1_text}
Round 2 (Challenges): {r2_text}

Each agent now gives their FINAL verdict, considering all arguments heard.
They may have shifted position based on the debate.

Return as JSON array:
[
  {{
    "agent": "Technical Chartist",
    "emoji": "📊",
    "final_stance": "BULLISH|BEARISH|NEUTRAL",
    "confidence": 75,
    "shifted": false,
    "statement": "After considering the debate, my final position is...",
    "key_condition": "This holds as long as price stays above $XXX"
  }},
  ...
]"""

        text = await self._call_gemini(prompt, temperature=0.3)
        return self._parse_json_response(text)

    def _tally_votes(self, final_round: list) -> dict:
        """Count votes and determine consensus."""
        if not isinstance(final_round, list):
            return {"consensus": "NEUTRAL", "bullish": 0, "bearish": 0, "neutral": 0,
                    "agreement_level": "unknown"}

        bullish = 0
        bearish = 0
        neutral = 0

        for item in final_round:
            if not isinstance(item, dict):
                continue
            stance = item.get("final_stance", item.get("stance", "NEUTRAL")).upper()
            if "BULL" in stance:
                bullish += 1
            elif "BEAR" in stance:
                bearish += 1
            else:
                neutral += 1

        total = bullish + bearish + neutral
        if total == 0:
            return {"consensus": "NEUTRAL", "bullish": 0, "bearish": 0, "neutral": 0,
                    "agreement_level": "unknown"}

        if bullish >= 4:
            consensus = "STRONG BUY"
            agreement = "strong"
        elif bullish >= 3:
            consensus = "BUY"
            agreement = "moderate"
        elif bearish >= 4:
            consensus = "STRONG SELL"
            agreement = "strong"
        elif bearish >= 3:
            consensus = "SELL"
            agreement = "moderate"
        elif bullish > bearish:
            consensus = "CAUTIOUS BUY"
            agreement = "weak"
        elif bearish > bullish:
            consensus = "CAUTIOUS SELL"
            agreement = "weak"
        else:
            consensus = "HOLD"
            agreement = "split"

        return {
            "consensus": consensus,
            "bullish": bullish,
            "bearish": bearish,
            "neutral": neutral,
            "agreement_level": agreement,
            "total_agents": total,
        }

    def _build_report_summaries(self, reports: dict) -> str:
        """Build concise summaries of all agent reports for debate context."""
        summaries = []

        for agent_name, report in reports.items():
            if isinstance(report, dict):
                signal = report.get("signal", {})
                signal_str = signal.get("signal", "N/A") if isinstance(signal, dict) else str(signal)
                score_str = signal.get("score", "N/A") if isinstance(signal, dict) else ""

                # Extract key data points
                key_data = []
                if "indicators" in report:
                    ind = report["indicators"]
                    if isinstance(ind, dict):
                        rsi = ind.get("rsi", {}).get("value", "N/A") if isinstance(ind.get("rsi"), dict) else "N/A"
                        key_data.append(f"RSI={rsi}")
                if "monte_carlo" in report:
                    mc = report["monte_carlo"]
                    if isinstance(mc, dict):
                        key_data.append(f"P(up)={mc.get('prob_above_current', 'N/A')}%")
                if "risk_score" in report:
                    rs = report["risk_score"]
                    if isinstance(rs, dict):
                        key_data.append(f"Risk={rs.get('level', 'N/A')}")
                if "dcf_valuation" in report:
                    dcf = report["dcf_valuation"]
                    if isinstance(dcf, dict):
                        key_data.append(f"DCF upside={dcf.get('upside_potential', 'N/A')}%")
                if "detected_patterns" in report:
                    patterns = report["detected_patterns"]
                    if isinstance(patterns, list) and patterns:
                        key_data.append(f"Pattern: {patterns[0].get('name', 'N/A')}")

                data_str = ", ".join(key_data) if key_data else "see full report"
                summaries.append(
                    f"**{agent_name}**: Signal={signal_str} (score={score_str}) | {data_str}"
                )

        return "\n".join(summaries)

    def _parse_json_response(self, text: str) -> list:
        """Parse JSON from Gemini response."""
        text = text.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1] if "\n" in text else text[3:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()
        if text.startswith("json"):
            text = text[4:].strip()
        try:
            result = json.loads(text)
            return result if isinstance(result, list) else [result]
        except json.JSONDecodeError:
            return [{"agent": "System", "statement": text[:500], "stance": "NEUTRAL"}]
