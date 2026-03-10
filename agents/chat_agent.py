"""
Report Chat Agent — Answers user questions about the analysis report.
Supports streaming token-by-token via Gemini's streaming API.
"""

import os
import json
import logging
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

logger = logging.getLogger("finassistant")


class ReportChatAgent:
    """AI agent that answers questions about the analysis report."""

    def __init__(self):
        self.model = genai.GenerativeModel("gemini-3-flash-preview")
        self._conversations = {}  # ticker -> chat history

    def _build_system_prompt(self, report_data: dict, section: str = None) -> str:
        """Build a system prompt with the full report as context."""
        ticker = report_data.get("ticker", "UNKNOWN")

        # Summarize the report into a digestible context
        reports = report_data.get("agent_reports", {})
        recommendation = report_data.get("recommendation", {})
        debate = report_data.get("debate", {})

        context_parts = [
            f"You are an expert financial advisor AI assistant. The user has just received "
            f"a comprehensive multi-agent analysis report for **{ticker}**. "
            f"Your job is to answer their questions about the report clearly and concisely.\n\n"
            f"Current price: ${report_data.get('current_price', 'N/A')}\n"
            f"Analysis time: {report_data.get('execution_time', 'N/A')}s\n\n"
        ]

        # Add each agent's report
        section_map = {
            "technical": "Technical Chartist",
            "macro": "Macro Strategist",
            "quant": "Quant Analyst",
            "risk": "Risk Sentinel",
            "fundamental": "Fundamental Analyst",
            "social": "Social Sentiment",
        }

        for key, agent_name in section_map.items():
            agent_report = reports.get(agent_name, {})
            if agent_report:
                # If user selected a specific section, include it with more detail
                is_focused = section and section.lower() == key
                prefix = ">>> FOCUSED SECTION <<<\n" if is_focused else ""
                context_parts.append(
                    f"{prefix}## {agent_name} Report\n"
                    f"{json.dumps(agent_report, indent=2, default=str)[:2000]}\n\n"
                )

        # CIO Recommendation
        if recommendation:
            context_parts.append(
                f"## CIO Recommendation\n"
                f"Action: {recommendation.get('action', 'N/A')}\n"
                f"Confidence: {recommendation.get('confidence', 'N/A')}%\n"
                f"Summary: {recommendation.get('executive_summary', 'N/A')}\n\n"
            )

        # Debate consensus
        if debate:
            voting = debate.get("voting", {})
            context_parts.append(
                f"## Debate Room Consensus\n"
                f"Consensus: {voting.get('consensus', debate.get('consensus', 'N/A'))}\n\n"
            )

        if section:
            focus_name = section_map.get(section.lower(), section)
            context_parts.append(
                f"\n**The user is specifically asking about the {focus_name} section. "
                f"Focus your answer on that area but reference other agents if relevant.**\n"
            )

        context_parts.append(
            "\nRules:\n"
            "- Be concise but thorough\n"
            "- Use numbers and data from the report when answering\n"
            "- If asked about something not in the report, say so honestly\n"
            "- Format your response with markdown for readability\n"
            "- Speak like a knowledgeable financial advisor, not a chatbot\n"
        )

        return "".join(context_parts)

    def start_conversation(self, ticker: str, report_data: dict, section: str = None):
        """Initialize or reset the conversation for a ticker."""
        system_prompt = self._build_system_prompt(report_data, section)
        self._conversations[ticker] = {
            "report": report_data,
            "history": [{"role": "user", "parts": [system_prompt]},
                        {"role": "model", "parts": ["Understood. I have the full analysis report. Ask me anything!"]}],
        }

    async def ask_streaming(self, ticker: str, question: str, report_data: dict = None, section: str = None):
        """Stream a response token-by-token using Gemini's streaming API.

        Yields text chunks as they are generated.
        """
        import asyncio

        # Ensure conversation exists
        if ticker not in self._conversations or report_data:
            if report_data:
                self.start_conversation(ticker, report_data, section)
            else:
                yield "I don't have the report context. Please run an analysis first."
                return

        conv = self._conversations[ticker]

        # Build the chat with history
        chat = self.model.start_chat(history=conv["history"])

        # Add section context if provided
        full_question = question
        if section:
            section_names = {
                "technical": "Technical Chartist",
                "macro": "Macro Strategist",
                "quant": "Quant Analyst",
                "risk": "Risk Sentinel",
                "fundamental": "Fundamental Analyst",
                "social": "Social Sentiment",
                "cio": "CIO Recommendation",
            }
            section_name = section_names.get(section.lower(), section)
            full_question = f"[Regarding the {section_name} section] {question}"

        try:
            # Use a queue to bridge sync streaming to async generator
            queue = asyncio.Queue()

            def _stream_sync():
                """Run the synchronous Gemini streaming in a thread."""
                try:
                    response = chat.send_message(full_question, stream=True)
                    for chunk in response:
                        if chunk.text:
                            queue.put_nowait(chunk.text)
                    queue.put_nowait(None)  # Signal completion
                except Exception as e:
                    queue.put_nowait(f"Error: {str(e)[:100]}")
                    queue.put_nowait(None)

            # Start streaming in a thread
            loop = asyncio.get_event_loop()
            task = loop.run_in_executor(None, _stream_sync)

            full_text = ""
            while True:
                # Wait for chunks with a timeout
                try:
                    chunk = await asyncio.wait_for(queue.get(), timeout=60)
                except asyncio.TimeoutError:
                    yield "Response timed out."
                    break

                if chunk is None:
                    break
                full_text += chunk
                yield chunk

            await task  # Ensure thread is done

            # Update conversation history
            if full_text:
                conv["history"].append({"role": "user", "parts": [full_question]})
                conv["history"].append({"role": "model", "parts": [full_text]})

                # Keep history manageable (last 20 turns)
                if len(conv["history"]) > 22:  # 2 system + 20 turns
                    conv["history"] = conv["history"][:2] + conv["history"][-20:]

        except Exception as e:
            logger.error(f"[ChatAgent] Streaming error: {e}")
            yield f"Sorry, I encountered an error: {str(e)[:100]}"
