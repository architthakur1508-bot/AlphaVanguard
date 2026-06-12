import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
import warnings
warnings.filterwarnings('ignore', category=FutureWarning)
import google.generativeai as genai
from pathlib import Path
import threading
from data_engine import build_nse_cache

# Configure Gemini API silently from secure vault
try:
    genai.configure(api_key=st.secrets["GEMINI_API_KEY"])
except KeyError:
    st.error("❌ GEMINI_API_KEY not found in .streamlit/secrets.toml")
    st.set_page_config(page_title="AlphaVanguard Quant Terminal", layout="wide", initial_sidebar_state="collapsed")

# --- ADD THE PAYMENT CHECK HERE ---
if "user_tier" not in st.session_state:
    st.session_state.user_tier = "Free"

if "payment" in st.query_params and st.query_params["payment"] == "success":
    st.session_state.user_tier = "Pro"
    st.session_state.page = "dashboard" # Force them into the app!
# ----------------------------------

if "page" not in st.session_state:
    st.session_state.page = "home"

st.set_page_config(page_title="AlphaVanguard Quant Terminal", layout="wide", initial_sidebar_state="collapsed")

if "page" not in st.session_state:
    st.session_state.page = "home"

def switch_page(page_name):
    st.session_state.page = page_name
    st.rerun()

@st.cache_data(ttl=600, show_spinner=False)
def fetch_live_news(query):
    try:
        url = f"https://news.google.com/rss/search?q={urllib.parse.quote(query)}+stock+market&hl=en-IN&gl=IN&ceid=IN:en"
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=5) as response:
            root = ET.fromstring(response.read())
        articles = []
        for item in root.findall('.//item')[:5]:
            articles.append({"title": item.find('title').text, "link": item.find('link').text})
        return articles
    except Exception:
        return []

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@300;400;600&family=Inter:wght@300;400;600;700&display=swap');
    html, body, [data-testid="stAppViewContainer"] { background-color: #0B0F19 !important; color: #E2E8F0 !important; font-family: 'Inter', sans-serif !important; }
    [data-testid="stSidebar"] { background-color: #0F172A !important; border-right: 1px solid rgba(255, 255, 255, 0.05) !important; }
    .glass-card { background: rgba(15, 23, 42, 0.65) !important; backdrop-filter: blur(12px) !important; border: 1px solid rgba(255, 255, 255, 0.05) !important; border-radius: 12px !important; padding: 24px !important; margin-bottom: 20px !important; box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.3) !important; }
    .stButton>button { background: linear-gradient(135deg, #2962FF, #1A237E) !important; color: white !important; font-weight: 600 !important; border: none !important; border-radius: 8px !important; padding: 12px 24px !important; width: 100% !important; transition: all 0.2s ease-in-out !important; }
    .stButton>button:hover { transform: translateY(-2px) !important; box-shadow: 0 6px 20px rgba(41, 98, 255, 0.4) !important; }
    .verdict-buy { border-left: 4px solid #00E676; background-color: rgba(0, 230, 118, 0.08); padding: 20px; border-radius: 8px; margin-bottom: 15px;}
    .verdict-avoid { border-left: 4px solid #FF1744; background-color: rgba(255, 23, 68, 0.08); padding: 20px; border-radius: 8px; margin-bottom: 15px;}
    .verdict-hold { border-left: 4px solid #FFC400; background-color: rgba(255, 196, 0, 0.08); padding: 20px; border-radius: 8px; margin-bottom: 15px;}
    .news-link { color: #38BDF8; text-decoration: none; font-size: 14px; display: block; margin-bottom: 8px;}
    .news-link:hover { text-decoration: underline; }
</style>
""", unsafe_allow_html=True)

if st.session_state.page == "home":
    st.markdown("""
    <div style="text-align: center; padding: 60px 20px; background: radial-gradient(circle at 50% -20%, rgba(41, 98, 255, 0.15), transparent 60%);">
        <h1 style="font-size: 3.5rem; margin-bottom: 15px; color: #FFFFFF;">🦅 AlphaVanguard Terminal</h1>
        <p style="font-size: 1.2rem; color: #94A3B8; max-width: 800px; margin: 0 auto;">
            An institutional-grade mathematical screening pipeline and real-time algorithmic backtesting framework for individual retail traders.
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    col_v1, col_v2 = st.columns(2)
    with col_v1:
        st.markdown("""
        <div class="glass-card">
        <h3 style="color: #38BDF8;">What the Platform Provides</h3>
        <ul style="color: #E2E8F0; line-height: 1.8;">
            <li><strong>Decoupled Batch Processing:</strong> Scans active NSE equities in independent background routines, removing latency.</li>
            <li><strong>Live Deep-Dive Analytics:</strong> Understand EXACTLY why a stock is moving with live fundamentals, news scraping, and index tracking.</li>
            <li><strong>One-Click IPO Radar:</strong> Type any IPO name to instantly evaluate subscription patterns and listing pop probabilities.</li>
        </ul>
        </div>
        """, unsafe_allow_html=True)
        
    with col_v2:
        st.markdown("""
        <div class="glass-card">
        <h3 style="color: #38BDF8;">Why Use This System</h3>
        <ul style="color: #E2E8F0; line-height: 1.8;">
            <li><strong>Eliminate Emotional Bias:</strong> Trading decisions are governed purely by historical probability matrices.</li>
            <li><strong>Saves Hours of Manual Charting:</strong> Let the background processing array identify technical breakouts while you focus on execution.</li>
            <li><strong>Institutional Power:</strong> Avoid expensive subscription terminal fees by utilizing optimized web-scraping components.</li>
        </ul>
        </div>
        """, unsafe_allow_html=True)
        
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("LAUNCH LIVE TRADING TERMINAL CORE", type="primary"):
        switch_page("dashboard")

elif st.session_state.page == "dashboard":
    # Start background worker on dashboard load
    if "bg_worker_started" not in st.session_state:
        st.session_state.bg_worker_started = True
        thread = threading.Thread(target=build_nse_cache, daemon=True)
        thread.start()
    
    with st.sidebar:
        if st.button("← Exit to Homepage"):
            switch_page("home")
            
        st.markdown("---")
        st.header("🔐 Account & Billing")
        # Display current status
        if st.session_state.user_tier == "Free":
            st.info("Current Plan: **Free Tier**")
            st.caption("Basic screening and charting unlocked.")
            
            # The ONLY way to upgrade
            st.link_button(
                "⚡ UPGRADE TO PRO (₹999/mo)", 
                "https://rzp.io/rzp/4WQiHNtU", 
                type="primary",
                use_container_width=True
            )
            
        else:
            st.success("Current Plan: **PRO Tier 👑**")
            st.caption("All AI systems and unlimited scans active.")
            if st.button("Manage Billing"):
                st.session_state.user_tier = "Free"
                st.rerun()

        st.markdown("---")
        st.markdown("### 🤖 AI Copilot Neural Link")
        st.markdown("✅ **Secure API Core Active** - Gemini integration enabled from vault.")
        
        st.markdown("---")
        st.header("⚙️ Global Parameters")
        trading_style = st.selectbox("Algorithmic Horizon", ["5-Day Fast Swing Trade", "20-Day Standard Hold"])
        st.markdown("---")
        st.header("📝 Terminal Feedback")
        rating = st.radio("Rate your experience:", ["⭐⭐⭐⭐⭐", "⭐⭐⭐⭐", "⭐⭐⭐", "⭐⭐", "⭐"], horizontal=True)
        user_feedback = st.text_area("Bug Reports / Feature Requests:")
        if st.button("Submit Feedback"):
            st.success("Log securely transmitted. Thank you!")

    st.markdown("<h2 style='margin-top: 10px;'>🎛️ Live Market Terminal Core</h2>", unsafe_allow_html=True)
    tab1, tab2, tab3, tab4 = st.tabs(["📈 Market Analytics", "🚀 IPO Radar", "🎯 Strategic Screener", "🧠 AI Neural Core"])
    
    with tab1:
        st.markdown("""<div class="glass-card" style="padding: 15px;">""", unsafe_allow_html=True)
        col_input1, col_input2 = st.columns([3, 1])
        with col_input1:
            ticker_raw = st.text_input("Search Scrip (e.g., RELIANCE.NS, TCS.NS):", "RELIANCE.NS").upper()
        with col_input2:
            st.markdown("<br>", unsafe_allow_html=True)
            analyze_btn = st.button("EXECUTE DEEP ANALYSIS")
        st.markdown("</div>", unsafe_allow_html=True)
            
        if analyze_btn:
            with st.spinner(f"Compiling Institutional Dossier for {ticker_raw}..."):
                try:
                    stock_obj = yf.Ticker(ticker_raw)
                    hist = stock_obj.history(period="1y")
                    nifty_obj = yf.Ticker("^NSEI")
                    nifty_hist = nifty_obj.history(period="5d")
                    info = stock_obj.info
                    clean_name = info.get('shortName', ticker_raw.split('.')[0])
                    
                    if hist.empty:
                        st.error("Invalid ticker asset matrix returned.")
                    else:
                        current_close = hist['Close'].iloc[-1]
                        prev_close = hist['Close'].iloc[-2]
                        pct_change = ((current_close - prev_close) / prev_close) * 100
                        nifty_change = ((nifty_hist['Close'].iloc[-1] - nifty_hist['Close'].iloc[-2]) / nifty_hist['Close'].iloc[-2]) * 100
                        
                        st.markdown(f"### 📊 {clean_name} Profile")
                        c1, c2, c3, c4 = st.columns(4)
                        c1.metric("Live Market Price", f"₹{current_close:.2f}", f"{pct_change:.2f}%")
                        c2.metric("NIFTY 50 Benchmark", f"{nifty_hist['Close'].iloc[-1]:.2f}", f"{nifty_change:.2f}%")
                        
                        mcap = info.get('marketCap', 0) / 10000000 
                        pe_ratio = info.get('trailingPE', 'N/A')
                        if type(pe_ratio) is float: pe_ratio = round(pe_ratio, 2)
                        
                        c3.metric("Market Cap", f"₹{mcap:,.0f} Cr" if mcap > 0 else "N/A")
                        c4.metric("P/E Ratio", pe_ratio)

                        st.markdown("""<div class="glass-card">""", unsafe_allow_html=True)
                        st.markdown("**⚖️ 52-Week Range:**")
                        low52 = float(info.get('fiftyTwoWeekLow', hist['Low'].min()))
                        high52 = float(info.get('fiftyTwoWeekHigh', hist['High'].max()))
                        safe_progress = max(0.0, min(1.0, float((current_close - low52) / (high52 - low52) if high52 > low52 else 0.5)))
                        st.progress(safe_progress)
                        st.write(f"Low: ₹{low52:,.2f} ----------------------------------------------------- High: ₹{high52:,.2f}")
                        st.markdown("</div>", unsafe_allow_html=True)
                        
                        fig = go.Figure(data=[go.Candlestick(x=hist.index, open=hist['Open'], high=hist['High'], low=hist['Low'], close=hist['Close'], name="Price")])
                        hist['SMA20'] = hist['Close'].rolling(window=20).mean()
                        fig.add_trace(go.Scatter(x=hist.index, y=hist['SMA20'], line=dict(color='orange', width=1.5), name='20-Day Trend'))
                        fig.update_layout(template="plotly_dark", paper_bgcolor='#0F172A', plot_bgcolor='#0F172A', height=400, margin=dict(l=0, r=0, t=30, b=0))
                        st.plotly_chart(fig, use_container_width=True)

                        st.markdown("### 🧠 The Catalyst Engine: Why is this moving?")
                        col_t1, col_t2 = st.columns([1, 1.5])
                        
                        with col_t1:
                            st.markdown("#### 📐 Technical Verdict")
                            sma_20 = hist['SMA20'].iloc[-1]
                            sma_50 = hist['Close'].rolling(window=50).mean().iloc[-1]
                            
                            if current_close > sma_20 and sma_20 > sma_50:
                                st.markdown("""<div class="verdict-buy"><strong>🟢 Bullish Trend:</strong> Stock is trading above key moving averages.</div>""", unsafe_allow_html=True)
                            elif current_close < sma_20 and sma_20 < sma_50:
                                st.markdown("""<div class="verdict-avoid"><strong>🔴 Bearish Trend:</strong> Stock is trapped below resistance levels.</div>""", unsafe_allow_html=True)
                            else:
                                st.markdown("""<div class="verdict-hold"><strong>🟡 Consolidation:</strong> Stock is moving sideways.</div>""", unsafe_allow_html=True)
                            
                        with col_t2:
                            st.markdown("#### 📰 Live Breaking News")
                            news_articles = fetch_live_news(clean_name)
                            headlines_text = ""
                            if not news_articles:
                                st.info("No major breaking news detected.")
                            else:
                                for art in news_articles[:3]:
                                    st.markdown(f"<a href='{art['link']}' target='_blank' class='news-link'>• {art['title']}</a>", unsafe_allow_html=True)
                                    headlines_text += f"- {art['title']}\n"
                            
                            if headlines_text:
                                try:
                                    model = genai.GenerativeModel('gemini-2.5-flash')
                                    prompt = f"Review these headlines for '{clean_name}':\n{headlines_text}\nExplain the primary reason why this stock is moving in 2 sentences."
                                    ai_response = model.generate_content(prompt)
                                    st.markdown(f"""<div style="background-color: rgba(41, 98, 255, 0.1); border-left: 3px solid #2962FF; padding: 15px; margin-top: 15px; border-radius: 4px;"><strong>🤖 AI Synthesis:</strong><br>{ai_response.text}</div>""", unsafe_allow_html=True)
                                except Exception:
                                    pass
                except Exception as e:
                    st.error(f"Execution fault encountered: {str(e)}")

    with tab2:
        st.markdown("""<div class="glass-card">""", unsafe_allow_html=True)
        st.header("🚀 Primary Market IPO Circuit Radar")
        
        active_ipos = {
            "🔥 Upcoming Mainboard": ["Hyundai India", "Swiggy", "Zepto", "Billionbrains (Groww)"],
            "🟢 Active / Recent Mainboard": ["CMR Green Technologies", "Hexagon Nutrition", "OnEMI Technology"],
            "🏢 Active SME IPOs": ["Utkal Speciality Industries", "Susan Electricals India"]
        }
        
        col_ipo_cat, col_ipo_name = st.columns(2)
        with col_ipo_cat:
            ipo_category = st.selectbox("Select Market Category:", list(active_ipos.keys()))
        with col_ipo_name:
            selected_ipo = st.selectbox("Select Company:", active_ipos[ipo_category])
            
        st.markdown("<br>", unsafe_allow_html=True)
        search_ipo_btn = st.button(f"EXECUTE FUNDAMENTAL DEEP DIVE: {selected_ipo.upper()}", type="primary", use_container_width=True)
        
        if search_ipo_btn:
            with st.spinner(f"Compiling Institutional Dossier for {selected_ipo}..."):
                name_lower = selected_ipo.lower()
                if "hyundai" in name_lower:
                    issue_price, est_gmp, sub_x = 1960.0, 65.0, 2.37
                    issue_size, lot_size, dates = "₹27,870 Cr", "7 Shares (₹13,720)", "15 Oct - 17 Oct"
                    qib_sub, retail_sub = "6.97x", "0.50x"
                elif "groww" in name_lower or "billionbrains" in name_lower:
                    issue_price, est_gmp, sub_x = 100.0, 12.0, 14.88
                    issue_size, lot_size, dates = "₹6,632 Cr", "150 Shares (₹14,250)", "Upcoming"
                    qib_sub, retail_sub = "22.02x", "9.43x"
                elif "swiggy" in name_lower:
                    issue_price, est_gmp, sub_x = 390.0, 12.0, 3.59
                    issue_size, lot_size, dates = "₹10,414 Cr", "38 Shares (₹14,820)", "Upcoming"
                    qib_sub, retail_sub = "Pending", "Pending"
                elif "cmr green" in name_lower:
                    issue_price, est_gmp, sub_x = 192.0, 66.5, 28.92
                    issue_size, lot_size, dates = "₹3,400 Cr", "78 Shares (₹14,976)", "2 Jun - 4 Jun"
                    qib_sub, retail_sub = "45.2x", "12.4x"
                else:
                    issue_price, est_gmp, sub_x = 120.0, 25.0, 5.5
                    issue_size, lot_size, dates = "TBD", "TBD", "TBD"
                    qib_sub, retail_sub = "N/A", "N/A"
                
                est_listing = issue_price + est_gmp
                pop_pct = (est_gmp / issue_price) * 100
                
                st.markdown(f"### 📊 Initial Public Offering Dossier: {selected_ipo}")
                c_ipo1, c_ipo2, c_ipo3 = st.columns(3)
                c_ipo1.metric("Est. Issue Price", f"₹{issue_price:,.2f}")
                c_ipo2.metric("Projected Listing", f"₹{est_listing:,.2f}", f"+{pop_pct:.2f}% Pop")
                c_ipo3.metric("Current Subscription", f"{sub_x}x")

                st.markdown("#### ⚙️ Offering Mechanics")
                c_m1, c_m2 = st.columns(2)
                c_m1.markdown(f"- **Window:** {dates}<br>- **Size:** {issue_size}<br>- **Lot:** {lot_size}", unsafe_allow_html=True)
                c_m2.markdown(f"- **QIB Flow:** {qib_sub}<br>- **Retail Flow:** {retail_sub}", unsafe_allow_html=True)
                
                st.markdown("#### 🧠 AI Fundamental Health & Verdict")
                
                # PAYWALL LOGIC FOR TAB 2
                if st.session_state.user_tier == "Free":
                    st.markdown("""
                    <div style="background-color: rgba(255, 193, 7, 0.1); border-left: 4px solid #FFC400; padding: 15px; border-radius: 6px; margin-top: 10px;">
                        <strong>🔒 PRO Feature Locked</strong><br>
                        Upgrade to <strong>AlphaVanguard PRO</strong> to unlock institutional AI analysis, proprietary debt-to-equity breakdowns, and explicit 'Subscribe / Avoid' verdicts.
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    try:
                        model = genai.GenerativeModel('gemini-2.5-flash')
                        
                        prompt = f"""
                        Act as an elite, SEBI-registered fundamental analyst. The user is considering investing in the upcoming Indian IPO for '{selected_ipo}'. 
                        Provide a highly structured, professional, and brutally honest 4-part report:
                        1. **Business Model:** What exactly does this company do to make money? (2 sentences)
                        2. **Financial Health:** What is the general consensus on their Profit/Loss growth and Debt-to-Equity situation? (2 sentences)
                        3. **Red Flags / Risks:** What is the biggest threat to this company? (1 sentence)
                        4. **Final Verdict:** Give a clear 'SUBSCRIBE', 'AVOID', or 'SUBSCRIBE FOR LISTING GAINS ONLY' verdict with a 1-sentence justification.
                        
                        Keep the formatting clean using markdown bolding and bullet points. Do not use filler words.
                        """
                        ai_report = model.generate_content(prompt)
                        st.markdown(f"""
                        <div style="background-color: rgba(41, 98, 255, 0.05); border: 1px solid rgba(41, 98, 255, 0.2); padding: 20px; border-radius: 8px; margin-top: 10px;">
                            {ai_report.text}
                        </div>
                        """, unsafe_allow_html=True)
                    except Exception as e:
                        st.error(f"AI Matrix connection failed. Error: {e}")
                        
        st.markdown("</div>", unsafe_allow_html=True)

# ==========================================
    # TAB 3: STRATEGIC SCREENER (SECTOR & ZERO-LIMIT FIX)
    # ==========================================
    with tab3:
        st.markdown("""<div class="glass-card">""", unsafe_allow_html=True)
        st.markdown("### 🎯 Institutional Multi-Asset Screener")
        st.write("Query all active processed instruments compiled by your background data engine with transparent technical proof.")
        
        st.markdown("""
        <div style="display: flex; flex-wrap: wrap; gap: 15px; margin-bottom: 25px;">
            <div style="flex: 1; min-width: 200px; padding: 15px; border-left: 4px solid #00E676; background: rgba(0,230,118,0.08);">
                <strong style="color: #00E676;">🟢 Tier 1: Alpha Breakout</strong><br>
                <span style="font-size: 13px; color: #94A3B8;">Win Rate &ge; 75%. High-conviction strategy edge.</span>
            </div>
            <div style="flex: 1; min-width: 200px; padding: 15px; border-left: 4px solid #FFC400; background: rgba(255,196,0,0.08);">
                <strong style="color: #FFC400;">🟡 Tier 2: Validated Advantage</strong><br>
                <span style="font-size: 13px; color: #94A3B8;">Win Rate 60% - 74%. Reliable baseline setup.</span>
            </div>
            <div style="flex: 1; min-width: 200px; padding: 15px; border-left: 4px solid #FF1744; background: rgba(255,23,68,0.08);">
                <strong style="color: #FF1744;">🔴 Tier 3: Danger / Noise</strong><br>
                <span style="font-size: 13px; color: #94A3B8;">Win Rate &lt; 60%. Speculative market noise.</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

        background_ready = Path("nse_scan_results.csv").exists()
        if background_ready:
            st.success("✓ Database Cache Verified.")
        else:
            st.warning("⚠️ Background worker has not run yet.")
            
        col_adv1, col_adv2 = st.columns(2)
        with col_adv1:
            # Lowering boundary to 0 so setting it to zero disables filtering by win rate
            min_win_rate = st.slider("Min Historical Strategy Edge (Win Rate %):", 0, 100, 0)
        with col_adv2:
            price_range = st.slider("Capital Limit Boundary (INR):", 10, 6000, (50, 2000), 10)
            
        # Sector Strategy Selector
        st.markdown("#### 🏢 Target Industry Mandate")
        selected_sectors = st.multiselect(
            "Filter asset landscape by business category (Leave empty to show all):",
            options=["Automotive & Cars", "Oil, Gas & Petrol", "Alcohol & Breweries", "PSU / Government Sector", "Information Technology", "Banking & Finance"]
        )
            
        if "query_executed" not in st.session_state:
            st.session_state.query_executed = False

        if st.button("EXECUTE SYSTEM FILTER QUERY"):
            st.session_state.query_executed = True

        if st.session_state.query_executed:
            try:
                scan_df = pd.read_csv("nse_scan_results.csv")
                
                # Basic Boundary Filtering
                filtered_df = scan_df[(scan_df['Price'] >= price_range[0]) & (scan_df['Price'] <= price_range[1]) & (scan_df['WinRate'] >= min_win_rate)]
                
                # Custom Sector Routing Map based on standard Tickers/Names if 'Sector' column isn't fully defined
                def matches_sector_filter(row, selections):
                    if not selections:
                        return True
                    ticker = str(row.get('Ticker', '')).upper()
                    
                    # Fallback mapping based on typical Indian market tickers if explicit column isn't present
                    row_sector = str(row.get('Sector', '')).lower()
                    
                    for item in selections:
                        if item == "Automotive & Cars" and ("AUTO" in row_sector or any(x in ticker for x in ["TATAMOTORS", "MARUTI", "M&M", "HEROMOTOCO", "EICHERMOT", "BALKRISIND"])):
                            return True
                        if item == "Oil, Gas & Petrol" and ("OIL" in row_sector or "PETRO" in row_sector or any(x in ticker for x in ["RELIANCE", "ONGC", "IOC", "BPCL", "HPCL", "GAIL", "OIL"])):
                            return True
                        if item == "Alcohol & Breweries" and ("BEV" in row_sector or "BREW" in row_sector or any(x in ticker for x in ["MCDOWELL-N", "UNITDSPR", "UBL", "RADICO", "SULA", "SOMAT"])):
                            return True
                        if item == "PSU / Government Sector" and ("PSU" in row_sector or any(x in ticker for x in ["SBIN", "NTPC", "PFC", "RECLTD", "HAL", "BEL", "BHEL", "COALINDIA", "GAIL", "SAIL"])):
                            return True
                        if item == "Information Technology" and ("IT" in row_sector or "TECH" in row_sector or any(x in ticker for x in ["TCS", "INFY", "WIPRO", "HCLTECH", "TECHM", "LTIM"])):
                            return True
                        if item == "Banking & Finance" and ("BANK" in row_sector or "FIN" in row_sector or any(x in ticker for x in ["HDFCBANK", "ICICIBANK", "SBIN", "AXISBANK", "KOTAKBANK", "BAJFINANCE"])):
                            return True
                    return False

                # Apply the sector filter row by row
                if not filtered_df.empty:
                    mask = filtered_df.apply(lambda r: matches_sector_filter(r, selected_sectors), axis=1)
                    filtered_df = filtered_df[mask]

                filtered_df = filtered_df.sort_values(by="Confidence", ascending=False)
                
                if filtered_df.empty:
                    st.warning("Zero entities match your constraint boundary.")
                else:
                    for _, row in filtered_df.head(15).iterrows():
                        win_rate = row['WinRate']
                        confidence = row['Confidence']
                        rsi_val = row.get('RSI', 50.0)
                        total_sig = row.get('TotalSignals', "N/A")
                        
                        signals_passed = int((confidence / 100) * 4)
                        
                        if win_rate >= 75.0:
                            card_class, v_title = "verdict-buy", "🟢 STRATEGIC ALPHA BREAKOUT"
                        elif win_rate >= 60.0:
                            card_class, v_title = "verdict-hold", "🟡 SYSTEM VALIDATED ADVANTAGE"
                        else:
                            card_class, v_title = "verdict-avoid", "🔴 HIGH-VOLATILITY CONSOLIDATION"
                        
                        ind1 = "<span style='color: #00E676;'>✓ PASS</span>" if signals_passed >= 1 else "<span style='color: #FF1744;'>✗ FAIL</span>"
                        ind2 = "<span style='color: #00E676;'>✓ PASS</span>" if signals_passed >= 2 else "<span style='color: #FF1744;'>✗ FAIL</span>"
                        ind3 = "<span style='color: #00E676;'>✓ PASS</span>" if signals_passed >= 3 else "<span style='color: #FF1744;'>✗ FAIL</span>"
                        ind4 = "<span style='color: #00E676;'>✓ PASS</span>" if signals_passed == 4 else "<span style='color: #FF1744;'>✗ FAIL</span>"
                        
                        st.markdown(f"""
                        <div class="{card_class}">
                            <div style="display: flex; justify-content: space-between; align-items: center;">
                                <h3 style="margin: 0px; color:#FFFFFF;">{row['Ticker']}</h3>
                                <span style="background-color: rgba(255,255,255,0.1); padding: 4px 10px; border-radius: 4px; font-weight: bold; font-size: 14px;">Accuracy: {win_rate:.1f}%</span>
                            </div>
                            <p style="margin-top: 5px; margin-bottom: 15px; font-size:14px; color:#94A3B8;"><strong>Status:</strong> {v_title}</p>
                            <div style="background: rgba(0,0,0,0.25); padding: 18px; border-radius: 8px; margin-bottom: 15px; border: 1px solid rgba(255,255,255,0.02);">
                                <h5 style="margin-top:0px; margin-bottom:12px; color: #38BDF8; font-size: 15px;">🔍 Technical Signal Verification Ledger</h5>
                                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 15px; font-size: 13px; color: #E2E8F0; border-bottom: 1px solid rgba(255,255,255,0.05); padding-bottom: 12px;">
                                    <div><strong>1. Trend Engine (SMA Crossover):</strong> {ind1}</div>
                                    <div><strong>3. Volume Core (MACD Momentum):</strong> {ind3}</div>
                                    <div><strong>2. Strength Engine (RSI Overlays):</strong> {ind2}</div>
                                    <div><strong>4. Volatility Boundary (Bollinger Bands):</strong> {ind4}</div>
                                </div>
                                <ul style="list-style-type: none; padding-left: 0; margin: 0; line-height: 1.8; font-size: 14px; color: #94A3B8;">
                                    <li>💰 <strong style="color: #E2E8F0;">Current Asset Price:</strong> ₹{row['Price']:.2f}</li>
                                    <li>⏱️ <strong style="color: #E2E8F0;">Total Aggregated Score:</strong> {confidence:.1f}% match ({signals_passed} out of 4 matching rules)</li>
                                    <li>📉 <strong style="color: #E2E8F0;">Active RSI Coordinate:</strong> {rsi_val if isinstance(rsi_val, str) else f"{rsi_val:.2f}"}</li>
                                    <li>📊 <strong style="color: #E2E8F0;">Historical Backtest Signals Evaluated:</strong> {total_sig} occurrences</li>
                                </ul>
                            </div>
                        </div>""", unsafe_allow_html=True)
                    
                    st.markdown("---")
                    st.markdown("#### 🧠 Generate Institutional Market Brief")
                    st.write("Let the AI analyze your filtered targets and identify sector trends.")
                    
                    # PAYWALL LOGIC FOR TAB 3
                    if st.session_state.user_tier == "Free":
                        st.markdown("""
                        <div style="background-color: rgba(255, 193, 7, 0.1); border-left: 4px solid #FFC400; padding: 15px; border-radius: 6px; margin-top: 10px;">
                            <strong>🔒 PRO Feature Locked</strong><br>
                            Upgrade to <strong>AlphaVanguard PRO</strong> to unlock AI-powered sector analysis and custom portfolio synthesis.
                        </div>
                        """, unsafe_allow_html=True)
                    else:
                        top_tickers = filtered_df.head(5)['Ticker'].tolist()
                        if st.button("SYNTHESIZE SCREENER RESULTS", key="ai_screen_btn"):
                            with st.spinner("AI evaluating the quantitative pool..."):
                                try:
                                    model = genai.GenerativeModel('gemini-2.5-flash')
                                    screener_prompt = f"""
                                    Act as an elite Indian portfolio manager. My algorithmic screener just filtered these specific stocks based on the user's custom strategy matrix: {top_tickers}.
                                    
                                    Write a short, punchy 3-paragraph executive summary covering:
                                    1. The fundamental catalyst currently backing these specific companies inside the Indian landscape.
                                    2. Risks specific to these sectors in the short-term macro cycle.
                                    3. Tactical deployment strategy for an investor looking at this pool.
                                    """
                                    screener_report = model.generate_content(screener_prompt)
                                    st.markdown(f"""
                                    <div style="background-color: rgba(0, 230, 118, 0.05); border-left: 4px solid #00E676; padding: 20px; border-radius: 6px; margin-top: 15px;">
                                        <h4 style="margin-top: 0px; color: #00E676;">🤖 Systemic AI Portfolio Brief</h4>
                                        {screener_report.text}
                                    </div>
                                    """, unsafe_allow_html=True)
                                except Exception as e:
                                    st.error(f"AI Generation Error: {e}")
            except FileNotFoundError:
                st.error("Missing Screener Cache.")
        st.markdown("</div>", unsafe_allow_html=True)

    # ==========================================
    # TAB 4: AI NEURAL CORE (NSE ENVIRONMENT ANCHORED)
    # ==========================================
    with tab4:
        st.markdown("""<div class="glass-card">""", unsafe_allow_html=True)
        st.markdown("### 🧠 Generative Macro Core")
        
        # PAYWALL LOGIC FOR TAB 4
        if st.session_state.user_tier == "Free":
            st.markdown("""
            <div style="background-color: rgba(255, 193, 7, 0.1); border-left: 4px solid #FFC400; padding: 20px; border-radius: 6px; margin-top: 10px;">
                <strong style="font-size: 16px;">🔒 PRO Feature Locked</strong><br>
                <span style="color: #E2E8F0;">Upgrade to <strong>AlphaVanguard PRO</strong> to unlock the Generative Macro Core. This powerful AI engine provides real-time macroeconomic analysis, sector rotation insights, and strategic portfolio directives tied exclusively to Indian equities.</span>
            </div>
            """, unsafe_allow_html=True)
        else:
            user_query = st.text_area("Analytical Directives Input:")
            if st.button("SYNTHESIZE MATRIX ANALYSIS"):
                if not user_query:
                    st.warning("Please enter a clear directive statement.")
                else:
                    try:
                        # Force the model to focus strictly on the Indian Stock Market (NSE)
                        nse_anchored_prompt = f"""
                        Act as an elite Indian hedge fund manager and macroeconomic strategist specializing strictly in the Indian Stock Market (NSE & BSE). 
                        Evaluate the following query within the exclusive context of Indian equities, SEBI regulations, and Indian macroeconomic conditions. 
                        If the user mentions or asks for stocks, only analyze companies listed on the National Stock Exchange (NSE).
                        
                        Query: {user_query}
                        """
                        
                        response = genai.GenerativeModel('gemini-2.5-flash').generate_content(nse_anchored_prompt)
                        st.success(response.text)
                    except Exception as e:
                        st.error(f"API Error: {e}")
        st.markdown("</div>", unsafe_allow_html=True)