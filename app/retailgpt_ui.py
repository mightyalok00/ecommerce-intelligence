"""Optional floating RetailGPT launcher and Streamlit dialog."""
import os
from dataclasses import asdict
from urllib.parse import quote

import pandas as pd
import streamlit as st

from app.retailgpt import respond

FACE = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 80"><circle cx="40" cy="38" r="36" fill="#159fe0" stroke="#17344a" stroke-width="2"/><ellipse cx="40" cy="45" rx="29" ry="28" fill="white"/><ellipse cx="31" cy="23" rx="10" ry="15" fill="white" stroke="#172b37"/><ellipse cx="49" cy="23" rx="10" ry="15" fill="white" stroke="#172b37"/><ellipse cx="34" cy="26" rx="3" ry="5" fill="#172b37"/><ellipse cx="46" cy="26" rx="3" ry="5" fill="#172b37"/><circle cx="40" cy="37" r="7" fill="#e83b39" stroke="#172b37"/><circle cx="38" cy="35" r="2" fill="white"/><path d="M40 44V56M19 50Q40 73 61 50M9 39L26 43M9 48L25 48M11 57L26 53M71 39L54 43M71 48L55 48M69 57L54 53" fill="none" stroke="#172b37" stroke-width="1.5" stroke-linecap="round"/><path d="M15 68Q40 76 65 68" fill="none" stroke="#d32f2f" stroke-width="6"/><circle cx="40" cy="73" r="6" fill="#ffd34e" stroke="#8d6615"/></svg>"""


def configured_key():
    key = os.getenv("OPENROUTER_API_KEY")
    if key:
        return key
    try:
        return st.secrets.get("OPENROUTER_API_KEY")
    except (FileNotFoundError, KeyError):
        return None


def show_reply(item):
    # Provider text is not trusted HTML or Markdown (including remote image links).
    st.text(item["answer"])
    st.caption(f"Source: {item['source']} · {item['provider']}")
    rows = item.get("rows", [])
    if not rows:
        return
    frame = pd.DataFrame(rows)
    st.dataframe(frame, hide_index=True)
    chart = item.get("chart")
    specs = {"forecast": ("week_start", "units_sold"), "monthly": ("month", "mysql_net_sales" if "mysql_net_sales" in frame else "net_sales"),
             "segments": ("segment", "customers"), "metrics": ("model", "mae"), "products": ("stock_code", "net_sales")}
    if chart in specs:
        x, y = specs[chart]
        if x in frame and y in frame:
            if chart in ("forecast", "monthly"):
                st.line_chart(frame, x=x, y=y)
            else:
                st.bar_chart(frame, x=x, y=y)
    st.download_button("Download report CSV", frame.to_csv(index=False), "retailgpt_report.csv",
                       key="retailgpt_export_" + str(item["id"]))


@st.dialog("RetailGPT · Retail analytics", width="large")
def chat_dialog(forecast_context=None):
    history = st.session_state.setdefault("retailgpt_history", [])
    st.caption("Historical retail evidence. Public report summaries may be sent to OpenRouter; customer-specific and live MySQL results remain local. Do not enter secrets.")
    use_llm = st.checkbox("Use OpenRouter free AI summaries", value=True, key="retailgpt_use_llm")
    if not configured_key():
        st.info("OpenRouter key not configured. Local analytics remain available.")
        use_llm = False
    if st.button("Clear conversation", key="retailgpt_clear"):
        st.session_state["retailgpt_history"] = []
        st.rerun(scope="fragment")
    for item in history:
        with st.chat_message(item["role"]):
            if item["role"] == "user":
                st.text(item["answer"])
            else:
                show_reply(item)
    suggestions = [
        ("Compare forecast models", "How did LSTM compare with Random Forest on MAE and RMSE?"),
        ("Explain monthly sales", "Show monthly net sales."),
        ("Summarize customer segments", "How do the three customer segments differ?"),
    ]
    if forecast_context:
        product, weeks, model = forecast_context
        suggestions.append((
            "Forecast this product",
            f"Forecast sales for product {product} for {weeks} weeks using {model}.",
        ))
    chosen = None
    with st.container(horizontal=True, gap="small"):
        for label, prompt in suggestions:
            if st.button(label, key=f"retailgpt_suggestion_{label}"):
                chosen = prompt
    question = st.chat_input("Ask about sales, forecasts or recommendations", max_chars=1000) or chosen
    if question:
        with st.spinner("Retrieving retail evidence..."):
            result = respond(question, api_key=configured_key(), use_llm=use_llm)
        # Avoid retaining secret-looking text; bounded browser-session history only.
        from app.retailgpt_nlp import safe_history_question
        safe_question = safe_history_question(question)
        next_id = st.session_state.get("retailgpt_next_id", 0) + 1
        st.session_state["retailgpt_next_id"] = next_id
        history.extend([{"role": "user", "answer": safe_question},
                        {"role": "assistant", "id": next_id, **asdict(result)}])
        st.session_state["retailgpt_history"] = history[-12:]
        st.rerun(scope="fragment")


def launcher(forecast_context=None):
    # The keyed container isolates the fixed-position styling from other widgets.
    icon = quote(FACE, safe="")
    if not st.session_state.get("retailgpt_launcher_seen"):
        st.html("""<style>
        @media (prefers-reduced-motion: no-preference) {
          .st-key-retailgpt_launcher button { animation: retail-launcher-enter 420ms ease-out; }
          @keyframes retail-launcher-enter {
            0% { transform: translateY(8px); opacity: .65; }
            65% { transform: translateY(-3px); }
          }
        }
        </style>""")
        st.session_state.retailgpt_launcher_seen = True
    st.html(f"""<style>
    .st-key-retailgpt_launcher {{position:fixed!important;bottom:1.35rem;right:1.35rem;width:76px!important;z-index:999;}}
    .st-key-retailgpt_launcher button {{width:72px;height:72px;border-radius:50%;padding:0;
      background: #159fe0 url('data:image/svg+xml,{icon}') center/cover no-repeat;
      border:2px solid white;box-shadow:0 4px 18px #17344a55;}}
    .st-key-retailgpt_launcher button p {{font-size:0;color:transparent;}}
    .st-key-retailgpt_launcher button:focus-visible {{outline:3px solid #eac02c;}}
    @media (max-width: 480px) {{
      .st-key-retailgpt_launcher {{width:56px!important;right:.8rem;bottom:.8rem;}}
      .st-key-retailgpt_launcher button {{width:54px;height:54px;}}
    }}
    @media (prefers-reduced-motion: no-preference) and (hover: hover) {{
      .st-key-retailgpt_launcher button {{transition: transform 140ms ease-out;}}
      .st-key-retailgpt_launcher button:hover {{transform: translateY(-3px);}}
    }}
    </style>""")
    with st.container(key="retailgpt_launcher"):
        if st.button("Open RetailGPT chat", key="retailgpt_open", help="Ask RetailGPT"):
            chat_dialog(forecast_context)
