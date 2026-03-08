import asyncio
import logging
from duckduckgo_search import DDGS
from .base_agent import BaseAgent

logger = logging.getLogger("finassistant")

class SocialSentimentAgent(BaseAgent):
    """
    Crawls social media and news using DuckDuckGo to gauge public sentiment
    and current retail/institutional chatter about a ticker.
    """

    def __init__(self):
        super().__init__(
            name="Social Sentiment Agent",
            role="Public Opinion & Trends Analyst",
            expertise="Social Media Chatter, Retail Sentiment, and Breaking News"
        )

    async def _fetch_duckduckgo_results(self, ticker: str) -> dict:
        """Fetches recent news, Reddit, and Twitter discussions via DuckDuckGo."""
        results = {"news": [], "reddit": [], "twitter": []}
        
        def scrape():
            try:
                with DDGS() as ddgs:
                    # 1. Recent News
                    news_results = list(ddgs.news(f"{ticker} stock", max_results=5))
                    results["news"] = [
                        {"title": r.get('title'), "date": r.get('date'), "source": r.get('source')} 
                        for r in news_results
                    ]

                    # 2. Reddit Discussions
                    reddit_results = list(ddgs.text(f"{ticker} stock site:reddit.com", max_results=5))
                    results["reddit"] = [
                        {"title": r.get('title'), "snippet": r.get('body')}
                        for r in reddit_results
                    ]

                    # 3. Twitter/X Mentions
                    twitter_results = list(ddgs.text(f"{ticker} stock site:twitter.com OR site:x.com", max_results=5))
                    results["twitter"] = [
                        {"title": r.get('title'), "snippet": r.get('body')}
                        for r in twitter_results
                    ]
            except Exception as e:
                logger.error(f"[Social Sentiment] DDGS scrape failed: {e}")
                
        # Run blocking scrape in an executor
        await asyncio.to_thread(scrape)
        return results

    async def analyze(self, ticker: str, context: dict = None) -> dict:
        """Analyze social and news sentiment."""
        logger.info(f"[{self.name}] Scanning social media and news for {ticker}...")
        
        # 1. Scrape the web
        scraped_data = await self._fetch_duckduckgo_results(ticker)
        
        # 2. Build the prompt
        prompt = f"""
        You are an expert Social Sentiment and Trends Analyst. Your job is to analyze 
        the provided recent news, Reddit discussions, and Twitter/X chatter for the 
        ticker {ticker} and determine the current market sentiment (Retail & General).
        
        Here is the raw scraped data from DuckDuckGo:
        ---
        NEWS:
        {scraped_data['news']}
        
        REDDIT CHATTER:
        {scraped_data['reddit']}
        
        TWITTER/X CHATTER:
        {scraped_data['twitter']}
        ---
        
        Analyze the data and output a structured JSON response evaluating the sentiment.
        
        Required JSON Structure:
        {{
            "executive_summary": "A 2-3 sentence summary of the current social and news sentiment.",
            "overall_sentiment": "BULLISH", "BEARISH", or "NEUTRAL",
            "sentiment_score": <int from 1 to 100, where 100 is extremely bullish and 1 is extremely bearish>,
            "key_themes": ["theme 1", "theme 2"],
            "retail_sentiment": "Describe how retail traders on Reddit/Twitter are reacting",
            "signal": {{
                "signal": "BUY", "SELL", or "HOLD",
                "score": <int 0-100 indicating confidence based on social momentum>
            }}
        }}
        """

        # 3. Ask Gemini to parse and analyze
        analysis = await self._ask_gemini_json(prompt)
        
        # Check for errors
        if "error" in analysis:
            return {
                "error": analysis["error"],
                "executive_summary": "Failed to analyze social sentiment.",
                "signal": {"signal": "HOLD", "score": 20}
            }

        # Save for debate context
        self._last_report = analysis
        return analysis
