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
    return float(v) if isinstance(v, (int, float)) and v == v else None  # v == v drops NaN


def _line(text: str, delta: int, note: str = "") -> str:
    return f"{text} ({note} {delta:+d})" if delta else f"{text} (중립)"


def fundamental(info: dict) -> dict:
    """Yahoo .info based, -4..+3. Lists every available metric; missing ones are skipped
    (KR stocks lack trailing PER/PBR)."""
    pts, reasons = 0, []
    pe = _num(info, "forwardPE")
    if pe is None:
        pe = _num(info, "trailingPE")
    if pe is not None:
        d, note = (-1, "적자 예상") if pe <= 0 else (1, "저평가") if pe < 15 else (-1, "고평가") if pe > 40 else (0, "")
        pts += d; reasons.append(_line(f"PER {pe:.1f}", d, note))
    roe = _num(info, "returnOnEquity")
    if roe is not None:
        d, note = (1, "수익성 우수") if roe >= 0.15 else (-1, "수익성 낮음") if roe < 0.05 else (0, "")
        pts += d; reasons.append(_line(f"ROE {roe:.0%}", d, note))
    de = _num(info, "debtToEquity")  # Yahoo gives percent, e.g. 150 = 150%
    if de is not None:
        d = -1 if de > 200 else 0
        pts += d; reasons.append(_line(f"부채비율 {de:.0f}%", d, "높음"))
    g = _num(info, "revenueGrowth")
    if g is not None:
        d, note = (1, "성장") if g >= 0.10 else (-1, "감소") if g < 0 else (0, "")
        pts += d; reasons.append(_line(f"매출 성장 {g:+.0%}", d, note))
    has_data = bool(reasons)
    return {"score": pts, "reasons": reasons or ["재무 데이터 없음"], "has_data": has_data}


def analyst(info: dict, price: float) -> dict:
    """Consensus rating (1=strong buy..5=sell) and target-price upside, -2..+2."""
    pts, reasons = 0, []
    rec = _num(info, "recommendationMean")
    if rec is not None:
        d, note = (1, "매수 의견") if rec <= 2 else (-1, "의견 약함") if rec >= 3 else (0, "")
        pts += d; reasons.append(_line(f"투자의견 {rec:.1f}/5", d, note))
    tgt = _num(info, "targetMeanPrice")
    if tgt and price:
        up = tgt / price - 1
        d, note = (1, "상승 여력") if up >= 0.20 else (-1, "목표가 초과") if up < 0 else (0, "")
        pts += d; reasons.append(_line(f"목표가 여력 {up:+.0%}", d, note))
    has_data = bool(reasons)
    return {"score": pts, "reasons": reasons or ["애널리스트 데이터 없음"], "has_data": has_data}


def verdict(total: int, technical_only: bool = False) -> str:
    """Combined thresholds; technical_only uses the -3..+4 technical scale so a failed
    Yahoo .info fetch doesn't read as a weaker signal."""
    buy, hold = (3, 1) if technical_only else (5, 2)
    return "매수 고려" if total >= buy else "관망" if total >= hold else "주의"
