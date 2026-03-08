"""
Quantitative Analyst Agent — Advanced statistical analysis, Monte Carlo simulation,
correlation matrices, volatility modeling, and probability-based forecasting.
"""

import os
import asyncio
import logging
import numpy as np
import pandas as pd
import yfinance as yf
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats
from datetime import datetime

from agents.base_agent import BaseAgent

logger = logging.getLogger("finassistant")

CHARTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "charts")
os.makedirs(CHARTS_DIR, exist_ok=True)


class QuantAnalystAgent(BaseAgent):
    """Expert in quantitative analysis, statistical modeling, and risk metrics."""

    def __init__(self):
        super().__init__(
            name="Quantitative Analyst",
            role="🔢 Head of Quantitative Research",
            expertise=(
                "Monte Carlo simulation, correlation analysis, volatility modeling, "
                "Sharpe/Sortino ratios, beta/alpha calculation, statistical anomaly detection, "
                "and probability distribution forecasting."
            )
        )

    async def analyze(self, ticker: str, context: dict = None) -> dict:
        """Full quantitative analysis."""
        # Use pre-fetched data from context if available
        data = None
        if context and "market_data" in context:
            data = context["market_data"].get("data_2y")
            if data is not None:
                logger.info(f"[{self.name}] Using pre-fetched 2y data ({len(data)} rows)")

        # Fallback to direct fetch
        if data is None or (hasattr(data, 'empty') and data.empty):
            data = await self._fetch_data(ticker)

        if data is None:
            return {"error": f"Could not fetch data for {ticker}"}

        returns = data["Close"].pct_change().dropna()

        # Statistical metrics
        stat_metrics = self._compute_statistics(returns, data)

        # Monte Carlo simulation
        monte_carlo = self._monte_carlo_simulation(data, returns)

        # Correlation analysis
        correlations = await self._correlation_analysis(ticker, data)

        # Anomaly detection
        anomalies = self._detect_anomalies(returns, data)

        # Risk metrics
        risk_metrics = self._compute_risk_metrics(returns, data)

        # Generate quant charts
        chart_paths = self._generate_quant_charts(ticker, data, returns, monte_carlo)

        # AI interpretation
        interpretation = await self._get_quant_interpretation(
            ticker, stat_metrics, monte_carlo, correlations, anomalies, risk_metrics
        )

        report = {
            "agent": self.name,
            "ticker": ticker,
            "statistics": stat_metrics,
            "monte_carlo": {
                "simulations": monte_carlo["num_sims"],
                "days_forward": monte_carlo["days"],
                "median_price": monte_carlo["median"],
                "mean_price": monte_carlo["mean"],
                "percentile_5": monte_carlo["p5"],
                "percentile_25": monte_carlo["p25"],
                "percentile_75": monte_carlo["p75"],
                "percentile_95": monte_carlo["p95"],
                "prob_above_current": monte_carlo["prob_up"],
                "prob_below_current": monte_carlo["prob_down"],
            },
            "correlations": correlations,
            "anomalies": anomalies,
            "risk_metrics": risk_metrics,
            "chart_paths": chart_paths,
            "interpretation": interpretation,
            "signal": self._generate_signal(monte_carlo, stat_metrics, risk_metrics),
        }
        self._last_report = report
        return report

    async def _fetch_data(self, ticker: str) -> pd.DataFrame:
        """Fetch 2 years of data for longer statistical analysis (fallback)."""
        from data_fetcher import fetch_market_data
        try:
            result = await fetch_market_data(ticker)
            if result and "data_2y" in result:
                return result["data_2y"]
            return None
        except Exception as e:
            logger.error(f"[{self.name}] Data fetch failed: {e}")
            return None

    def _compute_statistics(self, returns: pd.Series, data: pd.DataFrame) -> dict:
        """Compute advanced statistical metrics."""
        annual_return = float(returns.mean() * 252)
        annual_vol = float(returns.std() * np.sqrt(252))
        risk_free_rate = 0.045  # ~4.5% current rate

        # Sharpe Ratio
        sharpe = (annual_return - risk_free_rate) / annual_vol if annual_vol > 0 else 0

        # Sortino Ratio (only downside deviation)
        downside_returns = returns[returns < 0]
        downside_vol = float(downside_returns.std() * np.sqrt(252)) if len(downside_returns) > 0 else 0.0001
        sortino = (annual_return - risk_free_rate) / downside_vol

        # Skewness and Kurtosis
        skew = float(returns.skew())
        kurt = float(returns.kurtosis())

        # Maximum drawdown
        cumulative = (1 + returns).cumprod()
        rolling_max = cumulative.expanding().max()
        drawdown = (cumulative - rolling_max) / rolling_max
        max_drawdown = float(drawdown.min())

        # Win rate
        win_rate = float((returns > 0).sum() / len(returns) * 100)

        # Best and worst days
        best_day = float(returns.max() * 100)
        worst_day = float(returns.min() * 100)

        # Current price vs 52-week range
        high_52w = float(data["High"].tail(252).max())
        low_52w = float(data["Low"].tail(252).min())
        current = float(data["Close"].iloc[-1])
        range_position = (current - low_52w) / (high_52w - low_52w) * 100 if high_52w != low_52w else 50

        return {
            "annual_return": round(annual_return * 100, 2),
            "annual_volatility": round(annual_vol * 100, 2),
            "sharpe_ratio": round(sharpe, 3),
            "sortino_ratio": round(sortino, 3),
            "skewness": round(skew, 3),
            "kurtosis": round(kurt, 3),
            "max_drawdown": round(max_drawdown * 100, 2),
            "win_rate": round(win_rate, 1),
            "best_day": round(best_day, 2),
            "worst_day": round(worst_day, 2),
            "high_52w": round(high_52w, 2),
            "low_52w": round(low_52w, 2),
            "range_position": round(range_position, 1),
        }

    def _monte_carlo_simulation(self, data: pd.DataFrame, returns: pd.Series,
                                  num_sims: int = 1000, days: int = 30) -> dict:
        """Run Monte Carlo simulation for price forecasting."""
        current_price = float(data["Close"].iloc[-1])
        mu = float(returns.mean())
        sigma = float(returns.std())

        # Generate random walks
        simulations = np.zeros((num_sims, days))
        for i in range(num_sims):
            daily_returns = np.random.normal(mu, sigma, days)
            price_path = current_price * np.cumprod(1 + daily_returns)
            simulations[i] = price_path

        final_prices = simulations[:, -1]

        return {
            "num_sims": num_sims,
            "days": days,
            "current_price": round(current_price, 2),
            "median": round(float(np.median(final_prices)), 2),
            "mean": round(float(np.mean(final_prices)), 2),
            "p5": round(float(np.percentile(final_prices, 5)), 2),
            "p25": round(float(np.percentile(final_prices, 25)), 2),
            "p75": round(float(np.percentile(final_prices, 75)), 2),
            "p95": round(float(np.percentile(final_prices, 95)), 2),
            "prob_up": round(float((final_prices > current_price).mean() * 100), 1),
            "prob_down": round(float((final_prices < current_price).mean() * 100), 1),
            "simulations": simulations,
            "final_prices": final_prices,
        }

    async def _correlation_analysis(self, ticker: str, data: pd.DataFrame) -> dict:
        """Analyze correlation with market benchmarks and sector peers."""
        from data_fetcher import fetch_benchmark_data

        benchmarks = {
            "SPY": "S&P 500",
            "QQQ": "NASDAQ 100",
            "DIA": "Dow Jones",
            "IWM": "Russell 2000",
        }

        correlations = {}
        stock_returns = data["Close"].pct_change().dropna()

        for bench_ticker, bench_name in benchmarks.items():
            try:
                bench_data = await fetch_benchmark_data(bench_ticker, "1y")
                if not bench_data.empty:
                    bench_returns = bench_data["Close"].pct_change().dropna()
                    # Align dates
                    common_dates = stock_returns.index.intersection(bench_returns.index)
                    if len(common_dates) > 20:
                        corr = float(stock_returns.loc[common_dates].corr(bench_returns.loc[common_dates]))
                        correlations[bench_name] = round(corr, 3)
            except Exception:
                pass

        # Beta calculation (vs S&P 500)
        beta = None
        try:
            spy_data = await fetch_benchmark_data("SPY", "1y")
            if not spy_data.empty:
                spy_returns = spy_data["Close"].pct_change().dropna()
                common = stock_returns.index.intersection(spy_returns.index)
                if len(common) > 20:
                    cov = np.cov(stock_returns.loc[common].values, spy_returns.loc[common].values)
                    beta = round(float(cov[0, 1] / cov[1, 1]), 3)
        except Exception:
            pass

        return {"correlations": correlations, "beta": beta}

    def _detect_anomalies(self, returns: pd.Series, data: pd.DataFrame) -> list:
        """Detect statistical anomalies in price and volume."""
        anomalies = []

        # Price anomalies (z-score > 2)
        z_scores = stats.zscore(returns.dropna())
        recent_z = z_scores[-5:] if len(z_scores) >= 5 else z_scores

        for i, z in enumerate(recent_z):
            if abs(z) > 2:
                date_idx = len(returns) - len(recent_z) + i
                anomalies.append({
                    "type": "price",
                    "date": str(returns.index[date_idx].date()) if date_idx < len(returns) else "recent",
                    "z_score": round(float(z), 2),
                    "direction": "up" if z > 0 else "down",
                    "severity": "high" if abs(z) > 3 else "moderate"
                })

        # Volume anomalies
        volumes = data["Volume"].tail(60)
        vol_mean = volumes.mean()
        vol_std = volumes.std()
        if vol_std > 0:
            recent_vol = data["Volume"].tail(5)
            for i, (idx, vol) in enumerate(recent_vol.items()):
                z = (vol - vol_mean) / vol_std
                if abs(z) > 2:
                    anomalies.append({
                        "type": "volume",
                        "date": str(idx.date()) if hasattr(idx, 'date') else "recent",
                        "z_score": round(float(z), 2),
                        "direction": "spike" if z > 0 else "dry_up",
                        "volume": int(vol),
                        "avg_volume": int(vol_mean),
                    })

        return anomalies

    def _compute_risk_metrics(self, returns: pd.Series, data: pd.DataFrame) -> dict:
        """Compute advanced risk metrics."""
        current = float(data["Close"].iloc[-1])

        # Value at Risk — Parametric
        var_95 = float(np.percentile(returns, 5))
        var_99 = float(np.percentile(returns, 1))

        # Expected Shortfall (CVaR)
        cvar_95 = float(returns[returns <= var_95].mean()) if len(returns[returns <= var_95]) > 0 else var_95

        # Historical VaR in dollar terms
        var_95_dollar = round(current * abs(var_95), 2)
        var_99_dollar = round(current * abs(var_99), 2)

        return {
            "var_95": round(var_95 * 100, 2),
            "var_99": round(var_99 * 100, 2),
            "var_95_dollar": var_95_dollar,
            "var_99_dollar": var_99_dollar,
            "cvar_95": round(cvar_95 * 100, 2),
            "daily_vol": round(float(returns.std() * 100), 3),
        }

    def _generate_quant_charts(self, ticker: str, data: pd.DataFrame,
                                returns: pd.Series, mc: dict) -> list:
        """Generate quantitative analysis charts."""
        chart_paths = []
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # 1. Monte Carlo Simulation Chart
        try:
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6), facecolor="#0a0e27")

            simulations = mc["simulations"]
            days = mc["days"]
            current = mc["current_price"]

            # Plot simulation paths
            ax1.set_facecolor("#0a0e27")
            x = range(1, days + 1)
            for i in range(min(200, len(simulations))):
                color = "#00e67633" if simulations[i, -1] > current else "#ff174433"
                ax1.plot(x, simulations[i], color=color, alpha=0.15, linewidth=0.5)

            # Plot percentile bands
            p5_path = np.percentile(simulations, 5, axis=0)
            p25_path = np.percentile(simulations, 25, axis=0)
            p50_path = np.percentile(simulations, 50, axis=0)
            p75_path = np.percentile(simulations, 75, axis=0)
            p95_path = np.percentile(simulations, 95, axis=0)

            ax1.fill_between(x, p5_path, p95_path, alpha=0.1, color="#00d4ff")
            ax1.fill_between(x, p25_path, p75_path, alpha=0.2, color="#00d4ff")
            ax1.plot(x, p50_path, color="#00d4ff", linewidth=2, label="Median")
            ax1.axhline(y=current, color="#ff6b35", linestyle="--", alpha=0.8, label=f"Current ${current:.2f}")

            ax1.set_title(f"{ticker} — Monte Carlo ({mc['num_sims']} simulations, {days}d)",
                         color="white", fontsize=12, fontweight="bold")
            ax1.set_xlabel("Days Forward", color="white")
            ax1.set_ylabel("Price ($)", color="white")
            ax1.tick_params(colors="white")
            ax1.legend(fontsize=9, facecolor="#0a0e27", edgecolor="#333", labelcolor="white")
            for spine in ax1.spines.values():
                spine.set_color("#333")

            # Plot final price distribution
            ax2.set_facecolor("#0a0e27")
            final_prices = mc["final_prices"]
            n_bins = 50
            counts, bins, patches = ax2.hist(final_prices, bins=n_bins, alpha=0.7, edgecolor="none")
            for patch, b in zip(patches, bins):
                patch.set_facecolor("#00e676" if b > current else "#ff1744")
            ax2.axvline(x=current, color="#ff6b35", linestyle="--", linewidth=2, label=f"Current ${current:.2f}")
            ax2.axvline(x=mc["median"], color="#00d4ff", linestyle="-", linewidth=2, label=f"Median ${mc['median']:.2f}")

            ax2.set_title(f"Price Distribution in {days} Days", color="white", fontsize=12, fontweight="bold")
            ax2.set_xlabel("Price ($)", color="white")
            ax2.set_ylabel("Frequency", color="white")
            ax2.tick_params(colors="white")
            ax2.legend(fontsize=9, facecolor="#0a0e27", edgecolor="#333", labelcolor="white")

            # Add probability text
            ax2.text(0.02, 0.95, f"P(↑) = {mc['prob_up']}%", transform=ax2.transAxes,
                    color="#00e676", fontsize=12, fontweight="bold", va="top")
            ax2.text(0.02, 0.87, f"P(↓) = {mc['prob_down']}%", transform=ax2.transAxes,
                    color="#ff1744", fontsize=12, fontweight="bold", va="top")
            for spine in ax2.spines.values():
                spine.set_color("#333")

            plt.tight_layout()
            fname = f"{ticker}_montecarlo_{timestamp}.png"
            fpath = os.path.join(CHARTS_DIR, fname)
            fig.savefig(fpath, dpi=120, bbox_inches="tight", facecolor="#0a0e27")
            plt.close("all")
            chart_paths.append(fname)
        except Exception:
            pass

        # 2. Returns Distribution Chart
        try:
            fig, ax = plt.subplots(figsize=(10, 5), facecolor="#0a0e27")
            ax.set_facecolor("#0a0e27")

            returns_pct = returns * 100
            counts, bins, patches = ax.hist(returns_pct, bins=60, alpha=0.7, edgecolor="none", density=True)
            for patch, b in zip(patches, bins):
                patch.set_facecolor("#00e676" if b > 0 else "#ff1744")

            # Overlay normal distribution
            mu = returns_pct.mean()
            sigma = returns_pct.std()
            x_norm = np.linspace(mu - 4*sigma, mu + 4*sigma, 100)
            ax.plot(x_norm, stats.norm.pdf(x_norm, mu, sigma), color="#00d4ff",
                   linewidth=2, label=f"Normal(μ={mu:.2f}%, σ={sigma:.2f}%)")

            ax.axvline(x=0, color="white", linestyle="--", alpha=0.3)
            ax.set_title(f"{ticker} — Daily Returns Distribution", color="white", fontsize=12, fontweight="bold")
            ax.set_xlabel("Daily Return (%)", color="white")
            ax.set_ylabel("Density", color="white")
            ax.tick_params(colors="white")
            ax.legend(fontsize=9, facecolor="#0a0e27", edgecolor="#333", labelcolor="white")
            for spine in ax.spines.values():
                spine.set_color("#333")

            plt.tight_layout()
            fname = f"{ticker}_returns_dist_{timestamp}.png"
            fpath = os.path.join(CHARTS_DIR, fname)
            fig.savefig(fpath, dpi=120, bbox_inches="tight", facecolor="#0a0e27")
            plt.close("all")
            chart_paths.append(fname)
        except Exception:
            pass

        return chart_paths

    async def _get_quant_interpretation(self, ticker: str, stats_metrics: dict,
                                         monte_carlo: dict, correlations: dict,
                                         anomalies: list, risk: dict) -> str:
        """AI interpretation of quantitative findings."""
        anomaly_text = "\n".join(
            f"  - {a['type']} anomaly on {a['date']}: z-score={a['z_score']} ({a['direction']})"
            for a in anomalies
        ) if anomalies else "None detected"

        prompt = f"""You are the Head of Quantitative Research at a top quant fund. Analyze {ticker}:

STATISTICAL PROFILE:
- Annual Return: {stats_metrics['annual_return']}% | Volatility: {stats_metrics['annual_volatility']}%
- Sharpe: {stats_metrics['sharpe_ratio']} | Sortino: {stats_metrics['sortino_ratio']}
- Skewness: {stats_metrics['skewness']} | Kurtosis: {stats_metrics['kurtosis']}
- Max Drawdown: {stats_metrics['max_drawdown']}% | Win Rate: {stats_metrics['win_rate']}%
- 52-Week Range Position: {stats_metrics['range_position']}%

MONTE CARLO (1000 sims, 30 days):
- Current: ${monte_carlo['current_price']} → Median: ${monte_carlo['median']}
- 5th-95th percentile: ${monte_carlo['p5']} — ${monte_carlo['p95']}
- P(up): {monte_carlo['prob_up']}% | P(down): {monte_carlo['prob_down']}%

CORRELATIONS:
{correlations}

RISK:
- VaR 95%: {risk['var_95']}% (${risk['var_95_dollar']}) | VaR 99%: {risk['var_99']}%
- CVaR 95%: {risk['cvar_95']}%

ANOMALIES:
{anomaly_text}

Provide quantitative assessment: What do the numbers say? Is this statistically attractive?
Include: risk-adjusted return assessment, distribution characteristics, and probability-weighted outlook."""

        return await self._ask_gemini(prompt)

    def _generate_signal(self, mc: dict, stats_m: dict, risk: dict) -> dict:
        """Generate quantitative signal."""
        score = 0

        # Monte Carlo probability
        if mc["prob_up"] > 60:
            score += 25
        elif mc["prob_up"] < 40:
            score -= 25

        # Sharpe ratio
        if stats_m["sharpe_ratio"] > 1:
            score += 20
        elif stats_m["sharpe_ratio"] < 0:
            score -= 20

        # Range position
        if stats_m["range_position"] < 30:
            score += 15  # Near lows — potential upside
        elif stats_m["range_position"] > 80:
            score -= 10  # Near highs — limited upside

        # Risk consideration
        if abs(risk["var_95"]) > 4:
            score -= 15  # High daily risk

        score = max(-100, min(100, score))
        signal = "BULLISH" if score > 20 else "BEARISH" if score < -20 else "NEUTRAL"
        return {"signal": signal, "score": score}
