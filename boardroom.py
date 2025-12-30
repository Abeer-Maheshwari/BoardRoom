import streamlit as st
import os
import json
import time
import requests
import re
from groq import Groq
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# --- 0. CONFIGURATION ---
st.set_page_config(page_title="AI Boardroom - Enterprise", layout="wide")

st.markdown("""
    <style>
    /* Professional Financial Terminal Theme */
    .stApp {background-color: #111;}
    
    .terminal-log {
        font-family: 'Consolas', 'Monaco', monospace;
        background-color: #000;
        border-left: 3px solid #4CAF50;
        color: #ddd;
        padding: 15px;
        font-size: 0.85rem;
        margin-bottom: 20px;
    }
    
    .strategy-card {
        background-color: #1e1e1e;
        border: 1px solid #333;
        padding: 20px;
        border-radius: 4px;
        margin-bottom: 20px;
    }
    
    .strategy-header {
        color: #fff;
        font-size: 1.4rem;
        font-weight: 600;
        border-bottom: 1px solid #333;
        padding-bottom: 10px;
        margin-bottom: 10px;
    }
    
    .verdict-box {
        padding: 20px;
        border-radius: 4px;
        text-align: center;
        margin-top: 20px;
        font-weight: bold;
    }
    
    .verdict-approved { 
        border: 1px solid #2e7d32; 
        background: rgba(46, 125, 50, 0.1); 
        color: #4CAF50; 
    }
    
    .verdict-rejected { 
        border: 1px solid #c62828; 
        background: rgba(198, 40, 40, 0.1); 
        color: #ef5350; 
    }
    
    /* Override Streamlit Metrics */
    div[data-testid="stMetricValue"] {
        font-size: 1.8rem;
    }
    </style>
""", unsafe_allow_html=True)

# --- 1. THE CEO ENGINE ---
class ExecutiveAI:
    def __init__(self, api_key):
        self.client = Groq(api_key=api_key)
        self.model = "llama-3.3-70b-versatile"

    def formulate_strategy(self, company, context):
        prompt = f"""
        ROLE: CEO of {company}.
        CONTEXT: {context}
        
        TASK:
        1. Analyze the situation step-by-step.
        2. Create a bold strategic pivot.
        3. Generate a list of KEYWORDS for a Prediction Market search.
        
        CRITICAL: YOU must generate the Ticker and Common Aliases yourself.
        
        OUTPUT JSON ONLY (Strict Format):
        {{
            "thought_trace": "Analysis of liquidity position indicates...",
            "strategy_title": "Strategic Directive: Capital Reallocation",
            "execution_plan": "Immediate divestment of legacy assets.",
            "search_keywords": ["{company}", "STOCK_TICKER", "CEO_NAME"],
            "required_confidence": 0.60
        }}
        """
        try:
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.6,
                response_format={"type": "json_object"}
            )
            data = json.loads(completion.choices[0].message.content)
            
            if "search_keywords" not in data: 
                data["search_keywords"] = [company]
            
            return data
        except Exception as e:
            return {"error": f"Executive Logic Failure: {str(e)}"}

# --- 2. THE ORACLE ENGINE ---
class MarketOracle:
    def __init__(self):
        self.url = "https://api.elections.kalshi.com/trade-api/v2/markets"
        self.market_cache = []
        self.logs = []

    def log(self, msg):
        self.logs.append(msg)

    def _fetch_entire_catalog(self):
        if self.market_cache:
            return self.market_cache
        
        all_markets = []
        cursor = None
        limit = 100
        
        for _ in range(25):
            try:
                params = {"limit": limit, "status": "open"} 
                if cursor:
                    params["cursor"] = cursor
                
                r = requests.get(self.url, params=params, timeout=3)
                data = r.json()
                markets = data.get("markets", [])
                cursor = data.get("cursor")
                
                all_markets.extend(markets)
                
                if not cursor or not markets:
                    break
            except:
                break
        
        self.market_cache = all_markets
        return all_markets

    def consult(self, keywords):
        self.logs = []
        
        # 1. GET CATALOG
        catalog = self._fetch_entire_catalog()
        self.log(f"Market Catalog Loaded: {len(catalog)} active contracts")
        
        # 2. USE AI KEYWORDS
        self.log(f"Search Vectors: {keywords}")

        candidates = []

        # 3. MATCHING LOGIC
        for m in catalog:
            title = m.get("title", "").lower()
            ticker = m.get("ticker", "").lower()
            subtitle = m.get("subtitle", "").lower()
            
            market_text = f"{title} {ticker} {subtitle}"
            
            for query in keywords:
                q_clean = re.sub(r'\b(Inc\.?|Corp\.?|Will|Be|The|A)\b', '', query, flags=re.IGNORECASE).strip()
                if len(q_clean) < 2: continue
                
                tokens = q_clean.lower().split()
                if not tokens: continue

                matches = 0
                for token in tokens:
                    if token in market_text:
                        matches += 1
                
                match_ratio = matches / len(tokens)
                
                if match_ratio >= 0.6:
                    if "2099" in title: continue
                    if "pope" in title: continue

                    relevance = 1000 * match_ratio
                    vol = m.get("volume", 0)
                    score = relevance + (vol / 100)
                    
                    m["_score"] = score
                    m["_trigger"] = query
                    candidates.append(m)
                    break 

        # 4. RESULT
        if candidates:
            candidates.sort(key=lambda x: x["_score"], reverse=True)
            best = candidates[0]
            price = best.get("last_price") or best.get("yes_bid") or 0
            
            return {
                "found": True,
                "ticker": best["ticker"],
                "title": best["title"],
                "probability": price / 100.0,
                "volume": best.get("volume", 0),
                "triggered_by": best["_trigger"],
                "logs": self.logs
            }

        return {"found": False, "error": "No correlated markets identified in global catalog.", "logs": self.logs}

# --- 3. UI LAYER ---
def main():
    API_KEY = os.getenv("GROQ_API_KEY")

    st.sidebar.header("System Access")
    st.sidebar.info("Connection Established: Groq/Llama-3")

    st.title("AI Governance Boardroom")
    st.caption("Automated Strategic Analysis & Market Validation")
    st.markdown("---")

    col1, col2 = st.columns([1, 2], gap="large")

    with col1:
        st.subheader("Context Parameters")
        company = st.text_input("Entity Name", "Tesla Inc.")
        context = st.text_area("Situation Analysis", "Demand is slowing. Should we pivot?", height=150)
        
        if st.button("INITIATE EXECUTIVE REVIEW", type="primary", use_container_width=True):
            st.session_state["run_board"] = True
        else:
            st.session_state["run_board"] = False

    with col2:
        if st.session_state.get("run_board"):
            ceo = ExecutiveAI(API_KEY)
            oracle = MarketOracle()

            with st.status("Processing Executive Logic...", expanded=True) as status:
                plan = ceo.formulate_strategy(company, context)
                status.update(label="Strategy Formulated", state="complete")

            # Neural Trace
            trace_content = plan.get('thought_trace') or plan.get('reasoning') or "No trace available."
            with st.expander("Reasoning Trace", expanded=True):
                st.markdown(f'<div class="terminal-log">{trace_content}</div>', unsafe_allow_html=True)

            keywords = plan.get('search_keywords', [])
            k_str = ", ".join([f"{k}" for k in keywords])
            
            st.markdown(f"""
            <div class="strategy-card">
                <div class="strategy-header">{plan.get('strategy_title')}</div>
                <p>"{plan.get('execution_plan')}"</p>
                <hr style="border-color: #333;">
                <small style="color: #888;">TARGET VECTORS: {k_str}</small>
            </div>
            """, unsafe_allow_html=True)

            with st.spinner("Acquiring Market Data..."):
                market_data = oracle.consult(keywords)
                time.sleep(0.5)

            with st.expander("System Logs"):
                for log in market_data.get("logs", []):
                    st.text(log)

            if not market_data["found"]:
                st.warning(f"{market_data.get('error')}")
            else:
                prob = market_data['probability']
                req = plan.get('required_confidence', 0.5)
                
                c1, c2, c3 = st.columns(3)
                c1.metric("Validation Status", "CONFIRMED")
                c2.metric("Market Probability", f"{prob:.1%}")
                c3.metric("Required Threshold", f"{req:.0%}")
                
                st.caption(f"Contract: {market_data['title']} (Vol: ${market_data['volume']:,})")

                if prob >= req:
                    st.markdown(f"""
                    <div class="verdict-box verdict-approved">
                        PROPOSAL APPROVED<br>
                        <span style="font-weight:normal; font-size:0.9rem;">Market data supports strategic directive.</span>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.markdown(f"""
                    <div class="verdict-box verdict-rejected">
                        PROPOSAL REJECTED<br>
                        <span style="font-weight:normal; font-size:0.9rem;">Market confidence insufficient for execution.</span>
                    </div>
                    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()