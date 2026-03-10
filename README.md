# FinAssistant 🤖📈

An AI-powered multi-agent finance assistant that provides comprehensive stock analysis, market sentiment tracking, and investment recommendations using Gemini.

## 🌟 Overview
FinAssistant orchestrates multiple specialized AI agents to analyze the stock market from various perspectives. Instead of relying on a single AI model, it deploys a team of experts that debate and synthesize data into actionable, easy-to-read reports.

### The Agent Team
- **Technical Chartist**: Analyzes price action, indicators (RSI, MACD, EMA), and volume.
- **Fundamental Analyst**: Reviews company financials, P/E ratios, and insider trading data.
- **Quant Analyst**: Looks at statistical models and probability distributions.
- **Macro Strategist**: Evaluates the broader economic environment and sector performance.
- **Risk Sentinel**: Identifies potential downside risks, volatility, and exposure.
- **Social Sentiment Analyst**: Crawls Reddit, Twitter/X, and news to gauge retail momentum.
- **Debate Room**: A collaborative space where the agents debate their findings to find a consensus.
- **Chief Investment Officer (CIO)**: Synthesizes the debate into a final, executive recommendation.

## 🚀 Features
- **Multi-Agent Pipeline**: 6 distinct agents + an Orchestrator and CIO.
- **Real-Time Data**: Live market scraping (bypassing rate limits) and social sentiment tracking (Reddit/Twitter via DuckDuckGo Search).
- **Beautiful Dashboard**: A fast, responsive FastAPI/Vanilla JS web interface summarizing the analysis.

## 📸 Previews

### Landing Page & Dashboard
![Landing Page](assets/landing_page.png)
![Dashboard Overview](assets/dashboard.png)

### Floating Chat & AI Agent Interaction
![Chat Popup](assets/chat_popup.png)

## ⚙️ Setup & Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/EllouziMedAmin/finassistant.git
   cd finassistant
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up your environment variables:**
   Create a `.env` file in the root directory and add your API keys:
   ```env
   GEMINI_API_KEY=your_gemini_key_here
   HF_TOKEN=your_huggingface_token_here
   ```

4. **Run the Dashboard:**
   ```bash
   python main.py
   ```
   Open your browser to `http://localhost:8000`.

## 🧠 Architecture
1. **Pre-fetch Tier:** Fetches all market data once (HTTP scraping) and shares it with agents via context.
2. **Tier 1 (Data Specialists):** Technical, Macro, and Quant agents run in parallel.
3. **Tier 2 (Evaluators):** Fundamental, Risk, and Social Sentiment agents evaluate Tier 1 outputs.
4. **Tier 2.5 (Debate):** Agents discuss their conflicting or aligned views.
5. **Tier 3 (Synthesis):** The CIO Agent reviews the debate and outputs the final Buy/Hold/Sell signal.

## 🛠️ Built With
- **FastAPI** (Backend)
- **Google Gemini 2.0 Flash** (LLM Provider)
- **DuckDuckGo Search** (Web Scraping)
- **Vanilla JS / CSS** (Frontend Dashboard)
