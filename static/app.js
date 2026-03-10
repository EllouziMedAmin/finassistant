/**
 * AI Finance Assistant — Dashboard Application
 * Handles API calls, WebSocket progress, and UI rendering.
 */

// ---- State ----
let analysisData = null;
let ws = null;
let tradingChart = null;

// ---- Init ----
document.addEventListener("DOMContentLoaded", () => {
    initEventHandlers();
    connectWebSocket();
    loadWatchlist();
});

function initEventHandlers() {
    const input = document.getElementById("tickerInput");
    const btn = document.getElementById("analyzeBtn");

    input.addEventListener("keydown", (e) => {
        if (e.key === "Enter") runAnalysis();
    });

    btn.addEventListener("click", runAnalysis);

    document.getElementById("watchlistToggle").addEventListener("click", () => {
        document.getElementById("watchlistSidebar").classList.toggle("open");
    });

    document.getElementById("closeWatchlist").addEventListener("click", () => {
        document.getElementById("watchlistSidebar").classList.remove("open");
    });

    document.getElementById("addWatchlistBtn").addEventListener("click", addToWatchlist);
    document.getElementById("watchlistInput").addEventListener("keydown", (e) => {
        if (e.key === "Enter") addToWatchlist();
    });
}

// ---- WebSocket ----
function connectWebSocket() {
    const protocol = location.protocol === "https:" ? "wss:" : "ws:";
    ws = new WebSocket(`${protocol}//${location.host}/ws/progress`);

    ws.onmessage = (event) => {
        const msg = JSON.parse(event.data);
        if (msg.type === "progress") {
            updatePipelineStatus(msg.data);
            addThought(msg.data.detail);
        } else if (msg.type === "agent_report") {
            handleStreamedReport(msg.agent, msg.data);
        }
    };

    ws.onclose = () => {
        setTimeout(connectWebSocket, 3000);
    };
}

function updatePipelineStatus(data) {
    const detail = document.getElementById("pipelineDetail");
    detail.textContent = data.detail || "";

    const stage = data.stage;
    const tier1 = ["pa-chartist", "pa-strategist", "pa-quant"];
    const tier2 = ["pa-risk", "pa-fundamental", "pa-social"];
    const t1t2 = [...tier1, ...tier2];

    // Mark completed tiers
    if (stage === "tier2") {
        setAgentStatus(tier1, "done");
        setAgentStatus(tier2, "running");
    } else if (stage === "debate") {
        setAgentStatus(t1t2, "done");
        setAgentStatus(["pa-debate"], "running");
    } else if (stage === "cio") {
        setAgentStatus([...t1t2, "pa-debate"], "done");
        setAgentStatus(["pa-cio"], "running");
    } else if (stage === "complete") {
        setAgentStatus([...t1t2, "pa-debate", "pa-cio"], "done");
    } else if (stage === "tier1") {
        setAgentStatus(tier1, "running");
    }
}

function setAgentStatus(ids, status) {
    ids.forEach(id => {
        const el = document.getElementById(id);
        if (el) el.setAttribute("data-status", status);
    });
}

// ---- Analysis ----
async function runAnalysis() {
    const input = document.getElementById("tickerInput");
    const ticker = input.value.trim().toUpperCase();
    if (!ticker) return;

    const btn = document.getElementById("analyzeBtn");
    btn.disabled = true;
    btn.querySelector(".btn-text").textContent = "Analyzing...";

    // Show pipeline, hide welcome
    document.getElementById("welcomeScreen").style.display = "none";
    document.getElementById("pipelineStatus").style.display = "block";
    document.getElementById("mainContent").style.display = "none";
    document.getElementById("pipelineTicker").textContent = ticker;

    // Reset pipeline + thoughts
    document.querySelectorAll(".pipeline-agent").forEach(a => a.setAttribute("data-status", "waiting"));
    document.getElementById("pipelineDetail").textContent = "Initializing agents...";
    document.getElementById("thoughtsFeed").innerHTML = "";
    typewriterQueue = [];
    isTyping = false;

    // Reset all agent panel bodies
    ["chartist", "strategist", "quant", "risk", "fundamental", "social"].forEach(id => {
        const body = document.getElementById(`body-${id}`);
        if (body) body.innerHTML = '<div class="panel-loading">Waiting for analysis...</div>';
        const sig = document.getElementById(`signal-${id}`);
        if (sig) sig.textContent = "\u2014";
    });

    try {
        const response = await fetch(`/api/analyze/${ticker}`);
        const data = await response.json();

        if (data.error) {
            alert("Error: " + data.error);
            return;
        }

        analysisData = data;
        renderDashboard(data);

    } catch (err) {
        console.error("Analysis failed:", err);
        alert("Analysis failed. Check if the server is running.");
    } finally {
        btn.disabled = false;
        btn.querySelector(".btn-text").textContent = "Analyze";
        // Hide pipeline status after completion
        document.getElementById("pipelineStatus").style.display = "none";
    }
}

// ---- Handle Streamed Agent Reports ----
const agentPanelMap = {
    "Technical Chartist": { fn: "renderChartistPanel", id: "chartist" },
    "Macro Strategist": { fn: "renderStrategistPanel", id: "strategist" },
    "Quant Analyst": { fn: "renderQuantPanel", id: "quant" },
    "Risk Sentinel": { fn: "renderRiskPanel", id: "risk" },
    "Fundamental Analyst": { fn: "renderFundamentalPanel", id: "fundamental" },
    "Social Sentiment": { fn: "renderSocialPanel", id: "social" },
};

function handleStreamedReport(agentName, data) {
    const mapping = agentPanelMap[agentName];
    if (!mapping) return;

    // Render the individual panel immediately
    try {
        const renderFn = window[mapping.fn] || eval(mapping.fn);
        renderFn(data);
    } catch (e) {
        console.warn(`Could not render streamed report for ${agentName}:`, e);
    }

    // Add a completion thought
    addThought(`✅ ${agentName} has completed their analysis`);
}

// ---- Live Thoughts Feed (Typewriter Effect) ----
let typewriterQueue = [];
let isTyping = false;

function addThought(text) {
    if (!text) return;
    typewriterQueue.push(text);
    if (!isTyping) processNextThought();
}

function processNextThought() {
    if (typewriterQueue.length === 0) {
        isTyping = false;
        return;
    }
    isTyping = true;
    const text = typewriterQueue.shift();
    const feed = document.getElementById("thoughtsFeed");
    if (!feed) { isTyping = false; return; }

    const item = document.createElement("div");
    item.className = "thought-item thought-enter";
    const dot = document.createElement("span");
    dot.className = "thought-dot";
    const textSpan = document.createElement("span");
    textSpan.className = "thought-text";
    item.appendChild(dot);
    item.appendChild(textSpan);
    feed.appendChild(item);

    // Limit to 15 messages
    while (feed.children.length > 15) feed.removeChild(feed.firstChild);

    // Typewriter: stream character by character
    let i = 0;
    const speed = 12; // ms per character
    function typeChar() {
        if (i < text.length) {
            textSpan.textContent += text.charAt(i);
            i++;
            feed.scrollTop = feed.scrollHeight;
            setTimeout(typeChar, speed);
        } else {
            // Done typing this thought, process next
            setTimeout(processNextThought, 100);
        }
    }
    typeChar();
}

// ---- Render Dashboard (final reconciliation) ----
function renderDashboard(data) {
    document.getElementById("pipelineStatus").style.display = "none";
    document.getElementById("mainContent").style.display = "block";
    document.getElementById("mainContent").classList.add("fade-in");

    renderHero(data);
    renderRecommendation(data.recommendation);
    renderAgentPanels(data.agent_reports);
    renderDebate(data.debate);
    renderCharts(data.chart_paths);
    initChat(data.ticker);
}

// ---- Hero ----
function renderHero(data) {
    document.getElementById("stockTicker").textContent = data.ticker;

    const reports = data.agent_reports || {};
    const chartist = reports["Technical Chartist"] || {};

    // Price — try multiple sources
    const price = data.current_price || chartist.current_price || 0;
    document.getElementById("currentPrice").textContent = price > 0 ? `$${price.toFixed(2)}` : "$—";

    // Stock name from fundamental
    const fundamental = reports["Fundamental Analyst"] || {};
    const overview = fundamental.overview || {};
    document.getElementById("stockName").textContent = overview.name || overview.short_name || data.ticker;

    // Price change and trend from indicators
    const indicators = chartist.indicators || {};
    const rsi = indicators.rsi || {};
    const trend = chartist.trend || {};

    const changeEl = document.getElementById("priceChange");
    const direction = (trend.direction || "neutral").toLowerCase();
    const priceChange1d = chartist.price_change_1d;
    if (direction.includes("uptrend") || direction.includes("bullish")) {
        changeEl.textContent = `▲ ${priceChange1d != null ? priceChange1d.toFixed(2) + '%' : 'Uptrend'}`;
        changeEl.className = "price-change positive";
    } else if (direction.includes("downtrend") || direction.includes("bearish")) {
        changeEl.textContent = `▼ ${priceChange1d != null ? priceChange1d.toFixed(2) + '%' : 'Downtrend'}`;
        changeEl.className = "price-change negative";
    } else {
        changeEl.textContent = priceChange1d != null ? `${priceChange1d >= 0 ? '+' : ''}${priceChange1d.toFixed(2)}%` : "◆ Neutral";
        changeEl.className = "price-change";
    }

    // Quick Stats
    const qs = document.getElementById("quickStats");
    const stats = [];

    if (rsi.value != null) stats.push({ label: "RSI (14)", value: rsi.value.toFixed(1) });
    if (overview.market_cap_formatted) stats.push({ label: "Market Cap", value: overview.market_cap_formatted });
    if (overview.sector) stats.push({ label: "Sector", value: overview.sector });

    const risk = reports["Risk Sentinel"] || {};
    const riskScore = risk.risk_score || {};
    if (riskScore.level) stats.push({ label: "Risk Level", value: riskScore.level });

    // Add quant stats
    const quant = reports["Quant Analyst"] || {};
    const mc = quant.monte_carlo || {};
    if (mc.prob_above_current != null) stats.push({ label: "P(Up) 30d", value: `${mc.prob_above_current}%` });

    qs.innerHTML = stats.map(s =>
        `<div class="qs-item"><span>${s.label}</span><span class="qs-value">${s.value}</span></div>`
    ).join("");

    // TradingView-style chart using lightweight-charts
    renderLightweightChart(data);
}

function renderLightweightChart(data) {
    const container = document.getElementById("tradingViewChart");
    container.innerHTML = "";

    if (typeof LightweightCharts === "undefined") {
        container.innerHTML = '<p style="padding:20px;color:#8892b0">Chart library not loaded</p>';
        return;
    }

    const chart = LightweightCharts.createChart(container, {
        width: container.clientWidth,
        height: 350,
        layout: {
            background: { color: "#141a2e" },
            textColor: "#8892b0",
            fontSize: 12,
        },
        grid: {
            vertLines: { color: "rgba(30,42,74,0.5)" },
            horzLines: { color: "rgba(30,42,74,0.5)" },
        },
        crosshair: { mode: 0 },
        timeScale: { borderColor: "#1e2a4a", timeVisible: false },
        rightPriceScale: { borderColor: "#1e2a4a" },
    });

    tradingChart = chart;

    // Try to build candle data from the raw price data
    const reports = data.agent_reports || {};
    const chartist = reports["Technical Chartist"] || {};
    const prices = chartist.price_history || [];

    if (prices.length > 0) {
        const series = chart.addCandlestickSeries({
            upColor: "#00e676",
            downColor: "#ff1744",
            borderUpColor: "#00e676",
            borderDownColor: "#ff1744",
            wickUpColor: "#00e676",
            wickDownColor: "#ff1744",
        });
        series.setData(prices);
    } else {
        // Fallback: simple line using current price
        const series = chart.addLineSeries({
            color: "#00d4ff",
            lineWidth: 2,
        });
        const currentPrice = data.current_price || 100;
        const now = Math.floor(Date.now() / 1000);
        const day = 86400;
        const fakeData = [];
        let p = currentPrice * 0.95;
        for (let i = 90; i >= 0; i--) {
            p += (Math.random() - 0.48) * currentPrice * 0.01;
            fakeData.push({ time: now - i * day, value: parseFloat(p.toFixed(2)) });
        }
        series.setData(fakeData);
    }

    // Resize observer
    new ResizeObserver(() => {
        chart.applyOptions({ width: container.clientWidth });
    }).observe(container);
}

// ---- Recommendation ----
function renderRecommendation(rec) {
    if (!rec) return;

    const action = (rec.action || "HOLD").toUpperCase();
    const actionEl = document.getElementById("recAction");
    actionEl.textContent = action;

    const actionClass = action.includes("BUY") ? (action.includes("STRONG") ? "strong-buy" : "buy") :
        action.includes("SELL") ? (action.includes("STRONG") ? "strong-sell" : "sell") : "hold";
    actionEl.className = `rec-action ${actionClass}`;

    // Confidence gauge
    const confidence = rec.confidence || 50;
    const arc = document.getElementById("gaugeArc");
    const gaugeText = document.getElementById("gaugeText");
    const dashLen = (confidence / 100) * 157;
    arc.setAttribute("stroke-dasharray", `${dashLen} 157`);
    gaugeText.textContent = `${confidence}%`;

    // Summary
    document.getElementById("recSummary").textContent = rec.executive_summary || "";

    // Targets
    const targets = document.getElementById("recTargets");
    const targetItems = [];

    if (rec.entry_price) {
        const ep = rec.entry_price;
        targetItems.push({ label: "Entry", value: `$${ep.ideal || ep.max || "—"}` });
    }
    if (rec.stop_loss) {
        targetItems.push({ label: "Stop Loss", value: `$${rec.stop_loss}` });
    }
    if (rec.target_price) {
        const tp = rec.target_price;
        if (tp.conservative) targetItems.push({ label: "Target (Conservative)", value: `$${tp.conservative}` });
        if (tp.base) targetItems.push({ label: "Target (Base)", value: `$${tp.base}` });
        if (tp.optimistic) targetItems.push({ label: "Target (Optimistic)", value: `$${tp.optimistic}` });
    }
    if (rec.risk_reward_ratio) {
        targetItems.push({ label: "Risk/Reward", value: rec.risk_reward_ratio });
    }
    if (rec.time_horizon) {
        targetItems.push({ label: "Horizon", value: rec.time_horizon });
    }
    if (rec.position_size) {
        targetItems.push({ label: "Position", value: rec.position_size });
    }

    targets.innerHTML = targetItems.map(t =>
        `<div class="target-item"><div class="target-label">${t.label}</div><div class="target-value">${t.value}</div></div>`
    ).join("");

    // Reasons
    const reasons = document.getElementById("recReasons");
    const reasonsList = rec.key_reasons || [];
    if (reasonsList.length > 0) {
        reasons.innerHTML = `<h4>Key Reasons</h4>` +
            reasonsList.map(r => `<div class="reason-item"><span class="reason-bullet">▸</span> ${r}</div>`).join("");
    }

    // Add risks if present
    const risks = rec.risks_to_watch || [];
    if (risks.length > 0) {
        reasons.innerHTML += `<h4 style="margin-top:14px">Risks to Watch</h4>` +
            risks.map(r => `<div class="reason-item"><span class="reason-bullet" style="color:var(--accent-red)">▸</span> ${r}</div>`).join("");
    }
}

// ---- Agent Panels ----
function renderAgentPanels(reports) {
    if (!reports) return;

    // Technical Chartist
    const chartist = reports["Technical Chartist"];
    if (chartist) renderChartistPanel(chartist);

    // Macro Strategist
    const strategist = reports["Macro Strategist"];
    if (strategist) renderStrategistPanel(strategist);

    // Quant Analyst
    const quant = reports["Quant Analyst"];
    if (quant) renderQuantPanel(quant);

    // Risk Sentinel
    const risk = reports["Risk Sentinel"];
    if (risk) renderRiskPanel(risk);

    // Fundamental Analyst
    const fundamental = reports["Fundamental Analyst"];
    if (fundamental) renderFundamentalPanel(fundamental);

    // Social Sentiment
    const social = reports["Social Sentiment"];
    if (social) renderSocialPanel(social);
}

function setSignal(panelId, signal) {
    const el = document.getElementById(`signal-${panelId}`);
    if (!el || !signal) return;

    const sig = (typeof signal === "string" ? signal : signal.signal || "NEUTRAL").toUpperCase();
    el.textContent = sig;

    if (sig.includes("BULL") || sig.includes("BUY")) {
        el.className = "panel-signal bullish";
    } else if (sig.includes("BEAR") || sig.includes("SELL")) {
        el.className = "panel-signal bearish";
    } else {
        el.className = "panel-signal neutral";
    }
}

// --- Chartist ---
function renderChartistPanel(data) {
    setSignal("chartist", data.signal);
    const body = document.getElementById("body-chartist");
    let html = "";

    // Indicators
    const ind = data.indicators || {};
    const rsi = ind.rsi || {};
    const macd = ind.macd || {};
    const bb = ind.bollinger || {};
    const ema = ind.ema || {};
    const stoch = ind.stochastic || {};
    const vol = ind.volume || {};
    const atr = ind.atr || {};

    html += `<h4>Key Indicators</h4>`;
    if (rsi.value != null) html += `<div class="metric"><span>RSI (14)</span><span class="metric-value">${rsi.value.toFixed(1)} — ${rsi.status || ""}</span></div>`;
    if (macd.status) html += `<div class="metric"><span>MACD</span><span class="metric-value">${macd.status} (hist: ${macd.histogram || 0})</span></div>`;
    if (bb.upper != null) html += `<div class="metric"><span>Bollinger Bands</span><span class="metric-value">$${bb.lower?.toFixed(2)} — $${bb.upper?.toFixed(2)}${bb.squeeze ? ' ⚡ SQUEEZE' : ''}</span></div>`;
    if (ema.ema_20 != null) html += `<div class="metric"><span>EMA 20 / 50</span><span class="metric-value">$${ema.ema_20?.toFixed(2)} / $${ema.ema_50?.toFixed(2) || "—"}</span></div>`;
    if (ema.ema_200 != null) html += `<div class="metric"><span>EMA 200</span><span class="metric-value">$${ema.ema_200?.toFixed(2)}</span></div>`;
    if (stoch.k != null) html += `<div class="metric"><span>Stochastic K/D</span><span class="metric-value">${stoch.k?.toFixed(1)} / ${stoch.d?.toFixed(1)} — ${stoch.status || ""}</span></div>`;
    if (atr.value != null) html += `<div class="metric"><span>ATR (14)</span><span class="metric-value">$${atr.value?.toFixed(2)} (${atr.percentage?.toFixed(1)}%)</span></div>`;
    if (vol.ratio != null) html += `<div class="metric"><span>Volume</span><span class="metric-value">${vol.ratio?.toFixed(1)}x avg — OBV ${vol.obv_trend || ""}</span></div>`;

    // Support/Resistance
    const sr = data.support_resistance || {};
    if (sr.nearest_support || sr.nearest_resistance) {
        html += `<h4>Support / Resistance</h4>`;
        if (sr.nearest_support != null) html += `<div class="metric"><span>Nearest Support</span><span class="metric-value" style="color:var(--accent-green)">$${sr.nearest_support}</span></div>`;
        if (sr.nearest_resistance != null) html += `<div class="metric"><span>Nearest Resistance</span><span class="metric-value" style="color:var(--accent-red)">$${sr.nearest_resistance}</span></div>`;
    }

    // Patterns
    const patterns = data.detected_patterns || [];
    if (patterns.length > 0) {
        html += `<h4>Chart Patterns Detected</h4>`;
        patterns.forEach(p => {
            if (p.pattern === "ai_analysis") {
                html += `<div class="pattern-card"><em>${p.note || "AI analysis pending"}</em></div>`;
                return;
            }
            const cls = p.signal === "bullish" ? "bullish" : p.signal === "bearish" ? "bearish" : "";
            html += `<div class="pattern-card ${cls}">
                <strong>${p.name || p.pattern}</strong> — ${p.signal || ""} (confidence: ${p.confidence || "N/A"}%)
                ${p.target ? `<br>Target: $${p.target}` : ""}
            </div>`;
        });
    }

    // Trend
    const trend = data.trend || {};
    if (trend.direction) {
        html += `<h4>Trend Analysis</h4>`;
        html += `<div class="metric"><span>Direction</span><span class="metric-value">${trend.direction.replace(/_/g, ' ')}</span></div>`;
        if (trend.strength) html += `<div class="metric"><span>Strength</span><span class="metric-value">${trend.strength}</span></div>`;
        if (trend.momentum_5d != null) html += `<div class="metric"><span>Momentum 5d / 20d / 60d</span><span class="metric-value">${trend.momentum_5d}% / ${trend.momentum_20d}% / ${trend.momentum_60d}%</span></div>`;
    }

    // Interpretation
    if (data.interpretation) {
        html += `<h4>AI Interpretation</h4>`;
        html += `<div class="interpretation-text">${data.interpretation}</div>`;
    }

    body.innerHTML = html;
}

// --- Strategist ---
function renderStrategistPanel(data) {
    setSignal("strategist", data.signal);
    const body = document.getElementById("body-strategist");
    let html = "";

    // News items
    const news = data.news_items || data.news || [];
    if (Array.isArray(news) && news.length > 0) {
        html += `<h4>Key News</h4>`;
        news.forEach(n => {
            const impact = (n.impact || "medium").toLowerCase();
            html += `<div class="news-item">
                <div class="news-headline">${n.headline || n.title || "News"}</div>
                <div class="news-meta">
                    <span class="news-impact ${impact}">${impact.toUpperCase()}</span>
                    ${n.source ? ` · ${n.source}` : ""}
                    ${n.date ? ` · ${n.date}` : ""}
                </div>
            </div>`;
        });
    }

    // Macro analysis (structured rendering)
    if (data.macro_analysis) {
        html += `<h4>Macro Analysis</h4>`;
        const macro = typeof data.macro_analysis === "string"
            ? (() => { try { return JSON.parse(data.macro_analysis); } catch (e) { return null; } })()
            : data.macro_analysis;

        if (macro && typeof macro === "object") {
            const sectionIcons = {
                "GEOPOLITICAL RISK ASSESSMENT": "🌍",
                "MONETARY POLICY IMPACT": "🏦",
                "SECTOR ROTATION ANALYSIS": "🔄",
                "EARNINGS QUALITY & GUIDANCE": "📊",
                "COMPETITIVE LANDSCAPE SHIFTS": "⚔️",
                "MACRO VERDICT": "🎯"
            };
            for (const [key, val] of Object.entries(macro)) {
                if (!val || typeof val !== "object") continue;
                const icon = sectionIcons[key] || "📌";
                const title = key.replace(/_/g, " ");
                html += `<div class="macro-section">`;
                html += `<div class="macro-section-title">${icon} ${title}</div>`;
                if (val.overview) {
                    html += `<div class="macro-overview">${val.overview}</div>`;
                }
                // Render sub-fields as bullet points (skip overview)
                const subFields = Object.entries(val).filter(([k]) => k !== "overview");
                if (subFields.length > 0) {
                    html += `<ul class="macro-bullets">`;
                    for (const [subKey, subVal] of subFields) {
                        const label = subKey.replace(/_/g, " ").replace(/\b\w/g, c => c.toUpperCase());
                        if (Array.isArray(subVal)) {
                            html += `<li><strong>${label}:</strong><ul>`;
                            subVal.forEach(item => { html += `<li>${item}</li>`; });
                            html += `</ul></li>`;
                        } else {
                            html += `<li><strong>${label}:</strong> ${subVal}</li>`;
                        }
                    }
                    html += `</ul>`;
                }
                html += `</div>`;
            }
        } else {
            // Fallback: plain text
            const macroText = typeof data.macro_analysis === "string" ? data.macro_analysis : JSON.stringify(data.macro_analysis, null, 2);
            html += `<div class="interpretation-text">${macroText}</div>`;
        }
    }

    // Interpretation
    if (data.interpretation) {
        html += `<h4>AI Interpretation</h4>`;
        html += `<div class="interpretation-text">${data.interpretation}</div>`;
    }

    body.innerHTML = html || "<p>No data available</p>";
}

// --- Quant ---
function renderQuantPanel(data) {
    setSignal("quant", data.signal);
    const body = document.getElementById("body-quant");
    let html = "";

    // Statistics
    const stats = data.statistics || {};
    html += `<h4>Statistical Metrics</h4>`;
    if (stats.sharpe_ratio != null) html += `<div class="metric"><span>Sharpe Ratio</span><span class="metric-value">${stats.sharpe_ratio}</span></div>`;
    if (stats.sortino_ratio != null) html += `<div class="metric"><span>Sortino Ratio</span><span class="metric-value">${stats.sortino_ratio}</span></div>`;
    if (stats.annual_volatility != null) html += `<div class="metric"><span>Annual Volatility</span><span class="metric-value">${stats.annual_volatility}%</span></div>`;
    if (stats.annual_return != null) html += `<div class="metric"><span>Annual Return</span><span class="metric-value">${stats.annual_return}%</span></div>`;
    if (stats.max_drawdown != null) html += `<div class="metric"><span>Max Drawdown</span><span class="metric-value">${stats.max_drawdown}%</span></div>`;
    if (stats.win_rate != null) html += `<div class="metric"><span>Win Rate</span><span class="metric-value">${stats.win_rate}%</span></div>`;
    if (stats.skewness != null) html += `<div class="metric"><span>Skew / Kurtosis</span><span class="metric-value">${stats.skewness} / ${stats.kurtosis}</span></div>`;
    if (stats.range_position != null) html += `<div class="metric"><span>52W Range Position</span><span class="metric-value">${stats.range_position}%</span></div>`;

    // Monte Carlo
    const mc = data.monte_carlo || {};
    if (Object.keys(mc).length > 0) {
        html += `<h4>Monte Carlo Simulation</h4>`;
        if (mc.simulations != null) html += `<div class="metric"><span>Simulations</span><span class="metric-value">${mc.simulations.toLocaleString()}</span></div>`;
        if (mc.median_price != null) html += `<div class="metric"><span>Median Price (${mc.days_forward || 30}d)</span><span class="metric-value">$${mc.median_price}</span></div>`;
        if (mc.prob_above_current != null) html += `<div class="metric"><span>P(Price Up)</span><span class="metric-value" style="color:${mc.prob_above_current >= 50 ? 'var(--accent-green)' : 'var(--accent-red)'}">${mc.prob_above_current}%</span></div>`;
        if (mc.percentile_5 != null) html += `<div class="metric"><span>5th — 95th Percentile</span><span class="metric-value">$${mc.percentile_5} — $${mc.percentile_95}</span></div>`;
        if (mc.percentile_25 != null) html += `<div class="metric"><span>25th — 75th Percentile</span><span class="metric-value">$${mc.percentile_25} — $${mc.percentile_75}</span></div>`;
    }

    // Risk Metrics
    const rm = data.risk_metrics || {};
    if (Object.keys(rm).length > 0) {
        html += `<h4>Risk Metrics</h4>`;
        Object.entries(rm).forEach(([k, v]) => {
            if (v != null && typeof v !== 'object') html += `<div class="metric"><span>${k.replace(/_/g, ' ')}</span><span class="metric-value">${v}</span></div>`;
        });
    }

    // Interpretation
    if (data.interpretation) {
        html += `<h4>AI Interpretation</h4>`;
        html += `<div class="interpretation-text">${data.interpretation}</div>`;
    }

    body.innerHTML = html;
}

// --- Risk ---
function renderRiskPanel(data) {
    setSignal("risk", data.signal);
    const body = document.getElementById("body-risk");
    let html = "";

    // Risk Score
    const rs = data.risk_score || {};
    if (rs.score != null) {
        const color = rs.score >= 70 ? "var(--accent-red)" : rs.score >= 40 ? "var(--accent-yellow)" : "var(--accent-green)";
        html += `<h4>Overall Risk Score</h4>`;
        html += `<div style="font-size:24px;font-weight:800;font-family:var(--font-mono);color:${color};margin-bottom:8px">${rs.score}/100 <span style="font-size:14px">(${rs.level || ''})</span></div>`;
    }

    // VaR — try multiple possible data structures
    const var_a = data.var_analysis || {};
    const hist = var_a.historical || var_a;
    if (hist.var_95 || hist.var_95_pct != null) {
        html += `<h4>Value at Risk</h4>`;
        if (typeof hist.var_95 === 'object' && hist.var_95) {
            html += `<div class="metric"><span>VaR 95% (1-day)</span><span class="metric-value">${hist.var_95.pct}% ($${hist.var_95.dollar})</span></div>`;
            if (hist.var_99) html += `<div class="metric"><span>VaR 99% (1-day)</span><span class="metric-value">${hist.var_99.pct}% ($${hist.var_99.dollar})</span></div>`;
        } else if (hist.var_95_pct != null) {
            html += `<div class="metric"><span>VaR 95% (1-day)</span><span class="metric-value">${hist.var_95_pct}%</span></div>`;
        }
    }

    // Drawdown
    const dd = data.drawdown || {};
    if (dd.max_drawdown != null) {
        html += `<h4>Drawdown Analysis</h4>`;
        html += `<div class="metric"><span>Max Drawdown</span><span class="metric-value">${dd.max_drawdown}%</span></div>`;
        if (dd.current_drawdown_from_52w_high != null) html += `<div class="metric"><span>Current from 52W High</span><span class="metric-value">${dd.current_drawdown_from_52w_high}%</span></div>`;
        if (dd.max_drawdown_duration) html += `<div class="metric"><span>Max DD Duration</span><span class="metric-value">${dd.max_drawdown_duration}</span></div>`;
    }

    // Volatility Regime
    const vr = data.volatility_regime || {};
    if (vr.current_regime || vr.current_vol != null) {
        html += `<h4>Volatility Regime</h4>`;
        if (vr.current_regime) html += `<div class="metric"><span>Regime</span><span class="metric-value">${vr.current_regime}</span></div>`;
        if (vr.current_vol != null) html += `<div class="metric"><span>Current Vol</span><span class="metric-value">${vr.current_vol}%</span></div>`;
    }

    // Stress Tests
    const stress = data.stress_tests || [];
    if (Array.isArray(stress) && stress.length > 0) {
        html += `<h4>Stress Tests</h4>`;
        stress.forEach(s => {
            if (!s || typeof s !== 'object') return;
            html += `<div class="metric"><span>${s.scenario || 'Scenario'}</span><span class="metric-value" style="color:var(--accent-red)">${s.price_impact || 0}% → $${s.stressed_price || '—'}</span></div>`;
        });
    }

    // Liquidity
    const liq = data.liquidity || {};
    if (liq.bid_ask_spread != null || liq.avg_volume != null) {
        html += `<h4>Liquidity</h4>`;
        if (liq.avg_volume != null) html += `<div class="metric"><span>Avg Volume (20d)</span><span class="metric-value">${Number(liq.avg_volume).toLocaleString()}</span></div>`;
        if (liq.bid_ask_spread != null) html += `<div class="metric"><span>Bid-Ask Spread</span><span class="metric-value">${liq.bid_ask_spread}%</span></div>`;
        if (liq.assessment) html += `<div class="metric"><span>Assessment</span><span class="metric-value">${liq.assessment}</span></div>`;
    }

    // Position Sizing
    const ps = data.position_sizing || {};
    if (ps.recommended_shares != null) {
        html += `<h4>Position Sizing</h4>`;
        html += `<div class="metric"><span>Recommended Shares</span><span class="metric-value">${ps.recommended_shares}</span></div>`;
        if (ps.position_value != null) html += `<div class="metric"><span>Position Value</span><span class="metric-value">$${ps.position_value}</span></div>`;
        if (ps.position_pct_of_portfolio != null) html += `<div class="metric"><span>% of $10K Portfolio</span><span class="metric-value">${ps.position_pct_of_portfolio}%</span></div>`;
    }

    // Critical Events
    const events = data.critical_events || [];
    if (Array.isArray(events) && events.length > 0) {
        html += `<h4>Critical Events</h4>`;
        events.forEach(e => {
            if (typeof e === 'string') {
                html += `<div class="metric"><span>${e}</span></div>`;
            } else if (e && typeof e === 'object') {
                html += `<div class="metric"><span>${e.event || e.title || JSON.stringify(e)}</span></div>`;
            }
        });
    }

    // Interpretation
    if (data.interpretation) {
        html += `<h4>CRO Assessment</h4>`;
        html += `<div class="interpretation-text">${data.interpretation}</div>`;
    }

    body.innerHTML = html;
}

// --- Fundamental ---
function renderFundamentalPanel(data) {
    setSignal("fundamental", data.signal);
    const body = document.getElementById("body-fundamental");
    let html = "";

    // Overview
    const ov = data.overview || {};
    if (ov.name || ov.sector) {
        html += `<h4>Company Overview</h4>`;
        if (ov.name) html += `<div class="metric"><span>Company</span><span class="metric-value">${ov.name}</span></div>`;
        if (ov.sector) html += `<div class="metric"><span>Sector</span><span class="metric-value">${ov.sector} — ${ov.industry || ''}</span></div>`;
        if (ov.market_cap_formatted) html += `<div class="metric"><span>Market Cap</span><span class="metric-value">${ov.market_cap_formatted}</span></div>`;
    }

    // Ratios
    const ratios = data.ratios || {};
    if (Object.keys(ratios).length > 0) {
        html += `<h4>Valuation Ratios</h4>`;
        if (ratios.pe_trailing != null) html += `<div class="metric"><span>P/E (TTM / Fwd)</span><span class="metric-value">${ratios.pe_trailing} / ${ratios.pe_forward ?? "—"}</span></div>`;
        if (ratios.pb_ratio != null) html += `<div class="metric"><span>P/B</span><span class="metric-value">${ratios.pb_ratio}</span></div>`;
        if (ratios.peg_ratio != null) html += `<div class="metric"><span>PEG</span><span class="metric-value">${ratios.peg_ratio}</span></div>`;
        if (ratios.ev_ebitda != null) html += `<div class="metric"><span>EV/EBITDA</span><span class="metric-value">${ratios.ev_ebitda}</span></div>`;
        if (ratios.dividend_yield != null) html += `<div class="metric"><span>Dividend Yield</span><span class="metric-value">${ratios.dividend_yield}%</span></div>`;
        if (ratios.valuation_assessment) html += `<div style="font-size:12px;color:var(--accent-cyan);margin-top:6px">${ratios.valuation_assessment}</div>`;
    }

    // Growth
    const growth = data.growth || {};
    if (Object.keys(growth).length > 0 && !growth.error) {
        html += `<h4>Growth Metrics</h4>`;
        if (growth.revenue_yoy != null) html += `<div class="metric"><span>Revenue YoY</span><span class="metric-value">${growth.revenue_yoy}%</span></div>`;
        if (growth.earnings_yoy != null) html += `<div class="metric"><span>Earnings YoY</span><span class="metric-value">${growth.earnings_yoy}%</span></div>`;
        if (growth.revenue_cagr_3y != null) html += `<div class="metric"><span>Revenue CAGR 3Y</span><span class="metric-value">${growth.revenue_cagr_3y}%</span></div>`;
    }

    // Balance Sheet
    const bs = data.balance_sheet || {};
    if (Object.keys(bs).length > 0 && !bs.error) {
        html += `<h4>Balance Sheet</h4>`;
        if (bs.health) {
            const healthColor = bs.health === "STRONG" ? "var(--accent-green)" : bs.health === "WEAK" ? "var(--accent-red)" : "var(--accent-yellow)";
            html += `<div class="metric"><span>Health</span><span class="metric-value" style="color:${healthColor}">${bs.health}</span></div>`;
        }
        if (bs.debt_to_equity != null) html += `<div class="metric"><span>Debt/Equity</span><span class="metric-value">${bs.debt_to_equity}</span></div>`;
        if (bs.current_ratio != null) html += `<div class="metric"><span>Current Ratio</span><span class="metric-value">${bs.current_ratio}</span></div>`;
        if (bs.cash) html += `<div class="metric"><span>Cash</span><span class="metric-value">${bs.cash}</span></div>`;
        if (bs.total_debt) html += `<div class="metric"><span>Total Debt</span><span class="metric-value">${bs.total_debt}</span></div>`;
    }

    // DCF
    const dcf = data.dcf_valuation || {};
    if (Object.keys(dcf).length > 0 && !dcf.error) {
        html += `<h4>DCF Valuation</h4>`;
        if (dcf.intrinsic_value != null) {
            const color = dcf.undervalued ? "var(--accent-green)" : "var(--accent-red)";
            html += `<div class="metric"><span>Intrinsic Value</span><span class="metric-value" style="color:${color}">$${dcf.intrinsic_value}</span></div>`;
            if (dcf.upside_potential != null) html += `<div class="metric"><span>Upside Potential</span><span class="metric-value">${dcf.upside_potential}%</span></div>`;
        }
        if (dcf.note) html += `<div style="font-size:11px;color:var(--text-muted);margin-top:4px">${dcf.note}</div>`;
    }

    // Cash Flow
    const cf = data.cash_flow || {};
    if (Object.keys(cf).length > 0 && !cf.error) {
        html += `<h4>Cash Flow</h4>`;
        if (cf.free_cash_flow) html += `<div class="metric"><span>Free Cash Flow</span><span class="metric-value">${cf.free_cash_flow}</span></div>`;
        if (cf.fcf_yield != null) html += `<div class="metric"><span>FCF Yield</span><span class="metric-value">${cf.fcf_yield}%</span></div>`;
        if (cf.operating_cash_flow) html += `<div class="metric"><span>Operating CF</span><span class="metric-value">${cf.operating_cash_flow}</span></div>`;
    }

    // Insider Activity
    const insider = data.insider_activity || {};
    if (Object.keys(insider).length > 0 && !insider.error) {
        html += `<h4>Insider Activity</h4>`;
        if (insider.net_insider_sentiment) html += `<div class="metric"><span>Insider Sentiment</span><span class="metric-value">${insider.net_insider_sentiment}</span></div>`;
        if (insider.recent_buys != null) html += `<div class="metric"><span>Recent Buys / Sells</span><span class="metric-value">${insider.recent_buys} / ${insider.recent_sells || 0}</span></div>`;
    }

    // Interpretation
    if (data.interpretation) {
        html += `<h4>AI Interpretation</h4>`;
        html += `<div class="interpretation-text">${data.interpretation}</div>`;
    }

    body.innerHTML = html;
}

// --- Social Sentiment ---
function renderSocialPanel(data) {
    setSignal("social", data.signal);
    const body = document.getElementById("body-social");
    let html = "";

    // Overall Sentiment
    if (data.overall_sentiment) {
        html += `<h4>Overall Sentiment</h4>`;
        const color = data.overall_sentiment.includes("BULL") ? "var(--accent-green)" : data.overall_sentiment.includes("BEAR") ? "var(--accent-red)" : "var(--accent-yellow)";
        html += `<div style="font-size:24px;font-weight:800;font-family:var(--font-mono);color:${color};margin-bottom:8px">${data.overall_sentiment} <span style="font-size:14px">(${data.sentiment_score || 0}/100)</span></div>`;
    }

    // Key Themes
    const themes = data.key_themes || [];
    if (Array.isArray(themes) && themes.length > 0) {
        html += `<h4>Key Themes</h4>`;
        themes.forEach(t => {
            html += `<div class="metric" style="display:block;margin-bottom:6px"><span style="color:var(--text-primary)">• ${t}</span></div>`;
        });
    }

    // Retail Sentiment
    if (data.retail_sentiment) {
        html += `<h4>Retail Chatter</h4>`;
        html += `<div class="interpretation-text">${data.retail_sentiment}</div>`;
    }

    // Executive Summary
    if (data.executive_summary) {
        html += `<h4>Executive Summary</h4>`;
        html += `<div class="interpretation-text">${data.executive_summary}</div>`;
    }

    body.innerHTML = html;
}

// ---- Panel Toggle ----
function togglePanel(panelId) {
    const panel = document.getElementById(`panel-${panelId}`);
    if (panel) panel.classList.toggle("collapsed");
}

// ---- Debate ----
function renderDebate(debate) {
    const section = document.getElementById("debateSection");
    if (!debate || !debate.transcript) {
        section.style.display = "none";
        return;
    }
    section.style.display = "block";

    // Consensus
    const consensus = debate.voting || {};
    const consensusEl = document.getElementById("debateConsensus");
    const consensusText = consensus.consensus || "NEUTRAL";
    consensusEl.textContent = consensusText;

    if (consensusText.includes("BUY")) {
        consensusEl.className = "debate-consensus";
        consensusEl.style.color = "var(--accent-green)";
        consensusEl.style.background = "rgba(0,230,118,0.1)";
        consensusEl.style.border = "1px solid rgba(0,230,118,0.3)";
    } else if (consensusText.includes("SELL")) {
        consensusEl.className = "debate-consensus";
        consensusEl.style.color = "var(--accent-red)";
        consensusEl.style.background = "rgba(255,23,68,0.1)";
        consensusEl.style.border = "1px solid rgba(255,23,68,0.3)";
    } else {
        consensusEl.className = "debate-consensus";
        consensusEl.style.color = "var(--accent-yellow)";
        consensusEl.style.background = "rgba(255,171,64,0.1)";
        consensusEl.style.border = "1px solid rgba(255,171,64,0.3)";
    }

    // Voting
    const votingEl = document.getElementById("debateVoting");
    votingEl.innerHTML = `
        <div class="vote-item" style="color:var(--accent-green)">🟢 Bullish: ${consensus.bullish || 0}</div>
        <div class="vote-item" style="color:var(--accent-red)">🔴 Bearish: ${consensus.bearish || 0}</div>
        <div class="vote-item" style="color:var(--accent-yellow)">🟡 Neutral: ${consensus.neutral || 0}</div>
        <div class="vote-item" style="color:var(--text-secondary)">Agreement: ${consensus.agreement_level || "—"}</div>
    `;

    // Transcript
    const transcript = document.getElementById("debateTranscript");
    let html = "";

    (debate.transcript || []).forEach(round => {
        html += `<div class="debate-round">
            <div class="debate-round-title">Round ${round.round}: ${round.title}</div>`;

        const statements = round.statements || [];
        statements.forEach(s => {
            if (!s || typeof s !== "object") return;
            const stance = (s.final_stance || s.stance || "neutral").toLowerCase();
            const stanceClass = stance.includes("bull") ? "bullish" : stance.includes("bear") ? "bearish" : "neutral";
            const stanceBadgeClass = stanceClass;

            html += `<div class="debate-statement ${stanceClass}">
                <div>
                    <span class="debate-agent-name">${s.emoji || ""} ${s.agent || "Agent"}</span>
                    <span class="debate-stance-badge" style="background:rgba(${stanceClass === "bullish" ? "0,230,118" : stanceClass === "bearish" ? "255,23,68" : "255,171,64"},0.15);color:var(--accent-${stanceClass === "bullish" ? "green" : stanceClass === "bearish" ? "red" : "yellow"})">${(s.final_stance || s.stance || "").toUpperCase()}</span>
                    ${s.confidence ? `<span style="font-size:11px;color:var(--text-muted);margin-left:6px">(${s.confidence}%)</span>` : ""}
                </div>
                <div class="debate-text">${s.statement || ""}</div>
            </div>`;
        });

        html += `</div>`;
    });

    transcript.innerHTML = html;
}

// ---- Charts Gallery ----
function renderCharts(chartPaths) {
    const section = document.getElementById("chartsGallery");
    const grid = document.getElementById("chartsGrid");

    if (!chartPaths || chartPaths.length === 0) {
        section.style.display = "none";
        return;
    }

    section.style.display = "block";
    grid.innerHTML = chartPaths.map(path =>
        `<div class="chart-card" onclick="window.open('/api/charts/${path}','_blank')">
            <img src="/api/charts/${path}" alt="${path}" loading="lazy">
        </div>`
    ).join("");
}

// ---- Watchlist ----
async function loadWatchlist() {
    try {
        const res = await fetch("/api/watchlist");
        const data = await res.json();
        renderWatchlist(data.watchlist || []);
    } catch (e) {
        // Server might not be running yet
    }
}

async function addToWatchlist() {
    const input = document.getElementById("watchlistInput");
    const ticker = input.value.trim().toUpperCase();
    if (!ticker) return;

    try {
        const res = await fetch(`/api/watchlist/${ticker}`, { method: "POST" });
        const data = await res.json();
        renderWatchlist(data.watchlist || []);
        input.value = "";
    } catch (e) {
        console.error("Failed to add to watchlist:", e);
    }
}

function renderWatchlist(items) {
    const container = document.getElementById("watchlistItems");
    container.innerHTML = items.map(ticker =>
        `<div class="wl-item" onclick="document.getElementById('tickerInput').value='${ticker}';runAnalysis()">
            <span class="wl-ticker">${ticker}</span>
            <button class="wl-remove" onclick="event.stopPropagation();removeFromWatchlist('${ticker}')">✕</button>
        </div>`
    ).join("");
}

async function removeFromWatchlist(ticker) {
    try {
        const res = await fetch(`/api/watchlist/${ticker}`, { method: "DELETE" });
        const data = await res.json();
        renderWatchlist(data.watchlist || []);
    } catch (e) {
        console.error("Failed to remove from watchlist:", e);
    }
}

// ================================================
// ---- Report Q&A Chat Agent ----
// ================================================
let chatTicker = "";
let chatSection = "";
let chatBusy = false;

function initChat(ticker) {
    chatTicker = ticker;
    chatSection = "";
    chatBusy = false;

    // Show floating bubble
    const floatBtn = document.getElementById("chatFloatBtn");
    if (floatBtn) floatBtn.style.display = "flex";

    // Set ticker badge
    document.getElementById("chatTickerBadge").textContent = ticker;

    // Reset messages to initial greeting
    const msgs = document.getElementById("chatMessages");
    msgs.innerHTML = `
        <div class="chat-message ai-message">
            <div class="chat-avatar">🤖</div>
            <div class="chat-bubble">
                Hi! I've reviewed the full <strong>${ticker}</strong> analysis. Ask me anything about the report — or click a section above to focus your question.
            </div>
        </div>`;

    // Section chip handlers
    document.querySelectorAll(".section-chip").forEach(chip => {
        chip.addEventListener("click", () => {
            document.querySelectorAll(".section-chip").forEach(c => c.classList.remove("active"));
            chip.classList.add("active");
            chatSection = chip.dataset.section || "";

            // If a specific section is clicked, auto-send a question about it
            if (chatSection) {
                const sectionNames = {
                    technical: "Technical Chartist analysis",
                    macro: "Macro Strategist analysis",
                    quant: "Quantitative Analyst statistics",
                    risk: "Risk Sentinel assessment",
                    fundamental: "Fundamental Analyst valuation",
                    social: "Social Sentiment analysis",
                    cio: "CIO Recommendation"
                };
                const name = sectionNames[chatSection] || chatSection;
                const input = document.getElementById("chatInput");
                input.value = `Explain the ${name} in detail. What are the key takeaways?`;
                sendChatMessage();
            }
        });
    });

    // Enter key
    const input = document.getElementById("chatInput");
    input.onkeydown = (e) => {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            sendChatMessage();
        }
    };
}

function toggleChatPopup() {
    const popup = document.getElementById("chatPopup");
    const btn = document.getElementById("chatFloatBtn");
    if (!popup) return;
    const isOpen = popup.classList.contains("open");
    if (isOpen) {
        popup.classList.remove("open");
        btn && btn.classList.remove("active");
    } else {
        popup.classList.add("open");
        btn && btn.classList.add("active");
        // Focus input
        const input = document.getElementById("chatInput");
        if (input) setTimeout(() => input.focus(), 300);
        // Scroll messages to bottom
        const msgs = document.getElementById("chatMessages");
        if (msgs) msgs.scrollTop = msgs.scrollHeight;
    }
}

async function sendChatMessage() {
    if (chatBusy) return;
    const input = document.getElementById("chatInput");
    const question = input.value.trim();
    if (!question) return;

    chatBusy = true;
    input.value = "";
    const sendBtn = document.getElementById("chatSendBtn");
    sendBtn.disabled = true;

    const msgs = document.getElementById("chatMessages");

    // Add user message
    const userDiv = document.createElement("div");
    userDiv.className = "chat-message user-message";
    userDiv.innerHTML = `
        <div class="chat-bubble">${escapeHtml(question)}</div>
        <div class="chat-avatar">👤</div>`;
    msgs.appendChild(userDiv);

    // Add AI message skeleton with typing indicator
    const aiDiv = document.createElement("div");
    aiDiv.className = "chat-message ai-message";
    aiDiv.innerHTML = `
        <div class="chat-avatar">🤖</div>
        <div class="chat-bubble"><span class="typing-indicator"><span></span><span></span><span></span></span></div>`;
    msgs.appendChild(aiDiv);
    msgs.scrollTop = msgs.scrollHeight;

    const aiBubble = aiDiv.querySelector(".chat-bubble");

    try {
        const response = await fetch("/api/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ ticker: chatTicker, question, section: chatSection || undefined })
        });

        if (!response.ok) {
            const err = await response.json();
            aiBubble.textContent = `Error: ${err.error || "Something went wrong"}`;
            chatBusy = false;
            sendBtn.disabled = false;
            return;
        }

        // Read SSE stream
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let fullText = "";
        aiBubble.innerHTML = ""; // Clear typing indicator

        while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            const text = decoder.decode(value, { stream: true });
            const lines = text.split("\n");

            for (const line of lines) {
                if (line.startsWith("data: ")) {
                    const payload = line.slice(6).trim();
                    if (payload === "[DONE]") continue;

                    try {
                        const data = JSON.parse(payload);
                        if (data.text) {
                            fullText += data.text;
                            aiBubble.innerHTML = renderMarkdown(fullText);
                            msgs.scrollTop = msgs.scrollHeight;
                        }
                    } catch (e) {
                        // Skip malformed chunks
                    }
                }
            }
        }

        // Final render
        if (fullText) {
            aiBubble.innerHTML = renderMarkdown(fullText);
        }

    } catch (err) {
        console.error("Chat error:", err);
        aiBubble.textContent = "Connection error. Please try again.";
    }

    chatBusy = false;
    sendBtn.disabled = false;
    msgs.scrollTop = msgs.scrollHeight;
}

function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}

function renderMarkdown(text) {
    // Simple markdown renderer for chat bubbles
    return text
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
        .replace(/\*(.+?)\*/g, "<em>$1</em>")
        .replace(/`(.+?)`/g, "<code>$1</code>")
        .replace(/\n\n/g, "<br><br>")
        .replace(/\n/g, "<br>")
        .replace(/- (.+?)(?=<br>|$)/g, "• $1");
}
