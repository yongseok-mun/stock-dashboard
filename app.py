import pandas as pd
import streamlit as st
import yfinance as yf

from signals import score

st.set_page_config(page_title="주식 추천 대시보드", layout="wide")
st.title("📈 주식 추천 대시보드 (기술적 지표)")
st.caption("⚠️ 교육·참고용 규칙 기반 신호입니다. 투자 조언이 아니며, 투자 판단과 책임은 본인에게 있습니다.")

# 한국 종목: 코스피 .KS / 코스닥 .KQ
DEFAULT = "AAPL, MSFT, NVDA, TSLA, 005930.KS, 000660.KS, 035420.KS, 247540.KQ"
tickers = [t.strip().upper() for t in st.text_input("종목 티커 (쉼표 구분)", DEFAULT).split(",") if t.strip()]


@st.cache_data(ttl=3600)
def load(tickers: tuple) -> pd.DataFrame:
    df = yf.download(list(tickers), period="1y", auto_adjust=True, progress=False, group_by="ticker")
    return df


if not tickers:
    st.stop()
if st.button("🔄 데이터 새로고침"):  # Yahoo sometimes drops a ticker; the 1h cache would keep the miss
    load.clear()

data = load(tuple(tickers))
rows, closes = [], {}
for t in tickers:
    try:
        close = data[t]["Close"].dropna()
    except KeyError:
        close = pd.Series(dtype=float)
    if len(close) < 60:
        st.warning(f"{t}: 데이터가 없거나 부족합니다 (티커 확인)")
        continue
    s = score(close)
    closes[t] = close
    rows.append({"티커": t, "종가": round(float(close.iloc[-1]), 2),
                 "종가 날짜": close.index[-1].strftime("%Y-%m-%d"), "판정": s["verdict"],
                 "점수": s["score"], "RSI": s["rsi"], "근거": " / ".join(s["reasons"])})

if rows:
    table = pd.DataFrame(rows).sort_values("점수", ascending=False).reset_index(drop=True)
    st.dataframe(table, use_container_width=True, hide_index=True)

    pick = st.selectbox("차트 보기", table["티커"])
    c = closes[pick]
    st.line_chart(pd.DataFrame({"종가": c, "20일선": c.rolling(20).mean(), "50일선": c.rolling(50).mean()}))
