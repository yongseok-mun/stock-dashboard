import pandas as pd


def rsi(close: pd.Series, n: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + gain / loss)


def score(close: pd.Series) -> dict:
    """Rule-based technical score from -3 to +4. Needs >= 60 closes."""
    # shortcut: rules and thresholds are hand-picked, not backtested; backtest before trusting them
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

    return {"score": pts, "rsi": round(float(r), 1), "reasons": reasons}


def _num(info: dict, key: str):
    v = info.get(key)
    return float(v) if isinstance(v, (int, float)) else None


def fundamental(info: dict) -> dict:
    """Yahoo .info based, -4..+3. Missing fields are skipped (KR stocks lack trailing PER/PBR)."""
    pts, reasons = 0, []
    pe = _num(info, "forwardPE") or _num(info, "trailingPE")
    if pe is not None:
        if pe <= 0:
            pts -= 1; reasons.append("PER 음수 (적자 예상)")
        elif pe < 15:
            pts += 1; reasons.append(f"PER {pe:.1f} (저평가)")
        elif pe > 40:
            pts -= 1; reasons.append(f"PER {pe:.1f} (고평가)")
    roe = _num(info, "returnOnEquity")
    if roe is not None:
        if roe >= 0.15:
            pts += 1; reasons.append(f"ROE {roe:.0%} (수익성 우수)")
        elif roe < 0.05:
            pts -= 1; reasons.append(f"ROE {roe:.0%} (수익성 낮음)")
    de = _num(info, "debtToEquity")  # Yahoo gives percent, e.g. 150 = 150%
    if de is not None and de > 200:
        pts -= 1; reasons.append(f"부채비율 {de:.0f}% (높음)")
    g = _num(info, "revenueGrowth")
    if g is not None:
        if g >= 0.10:
            pts += 1; reasons.append(f"매출 성장 {g:+.0%}")
        elif g < 0:
            pts -= 1; reasons.append(f"매출 감소 {g:+.0%}")
    if not reasons:
        reasons.append("재무 데이터 없음")
    return {"score": pts, "reasons": reasons}


def analyst(info: dict, price: float) -> dict:
    """Consensus rating (1=strong buy..5=sell) and target-price upside, -2..+2."""
    pts, reasons = 0, []
    rec = _num(info, "recommendationMean")
    if rec is not None:
        if rec <= 2:
            pts += 1; reasons.append(f"애널리스트 매수 의견 ({rec:.1f}/5)")
        elif rec >= 3:
            pts -= 1; reasons.append(f"애널리스트 의견 약함 ({rec:.1f}/5)")
    tgt = _num(info, "targetMeanPrice")
    if tgt and price:
        up = tgt / price - 1
        if up >= 0.20:
            pts += 1; reasons.append(f"목표가 대비 {up:+.0%} 여력")
        elif up < 0:
            pts -= 1; reasons.append(f"현재가가 목표가 초과 ({up:+.0%})")
    if not reasons:
        reasons.append("애널리스트 데이터 없음")
    return {"score": pts, "reasons": reasons}


def verdict(total: int) -> str:
    return "매수 고려" if total >= 5 else "관망" if total >= 2 else "주의"
