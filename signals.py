import pandas as pd


def rsi(close: pd.Series, n: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + gain / loss)


def score(close: pd.Series) -> dict:
    """Rule-based technical score from -3 to +4. Needs >= 60 closes."""
    sma20, sma50 = close.rolling(20).mean(), close.rolling(50).mean()
    macd = close.ewm(span=12, adjust=False).mean() - close.ewm(span=26, adjust=False).mean()
    signal = macd.ewm(span=9, adjust=False).mean()
    r = rsi(close).iloc[-1]

    reasons = []
    pts = 0
    if close.iloc[-1] > sma50.iloc[-1]:
        pts += 1; reasons.append("주가 > 50일선 (상승 추세)")
    if sma20.iloc[-1] > sma50.iloc[-1]:
        pts += 1; reasons.append("20일선 > 50일선 (골든크로스 상태)")
    if macd.iloc[-1] > signal.iloc[-1]:
        pts += 1; reasons.append("MACD > 시그널 (모멘텀 양호)")
    elif macd.iloc[-1] < signal.iloc[-1]:
        pts -= 1; reasons.append("MACD < 시그널 (모멘텀 약화)")
    if r < 30:
        pts += 1; reasons.append(f"RSI {r:.0f} (과매도, 반등 가능)")
    elif r > 70:
        pts -= 2; reasons.append(f"RSI {r:.0f} (과매수, 추격 주의)")

    verdict = "매수 고려" if pts >= 3 else "관망" if pts >= 1 else "주의"
    return {"score": pts, "verdict": verdict, "rsi": round(float(r), 1), "reasons": reasons}
