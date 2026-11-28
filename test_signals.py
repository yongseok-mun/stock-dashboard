import numpy as np
import pandas as pd

from signals import analyst, fundamental, score, verdict

up = pd.Series(np.linspace(100, 200, 120))  # straight-line rally -> overbought
down = up[::-1].reset_index(drop=True)      # straight-line crash -> oversold

u, d = score(up), score(down)
assert any("상승 추세" in r for r in u["reasons"]), u
assert any("과매수" in r for r in u["reasons"]), u
assert any("과매도" in r for r in d["reasons"]), d
assert not any("상승 추세" in r for r in d["reasons"]), d
assert 0 <= u["rsi"] <= 100 and 0 <= d["rsi"] <= 100
flat = score(pd.Series([100.0] * 120))  # MACD == signal -> neutral
assert flat["score"] == 0 and not any("MACD" in r for r in flat["reasons"]), flat
good = {"forwardPE": 10, "returnOnEquity": 0.2, "debtToEquity": 50, "revenueGrowth": 0.2,
        "recommendationMean": 1.5, "targetMeanPrice": 150}
bad = {"forwardPE": -5, "returnOnEquity": 0.01, "debtToEquity": 300, "revenueGrowth": -0.1,
       "recommendationMean": 3.5, "targetMeanPrice": 80}
assert fundamental(good)["score"] == 3 and fundamental(bad)["score"] == -4
assert analyst(good, 100)["score"] == 2 and analyst(bad, 100)["score"] == -2
assert fundamental({"forwardPE": None, "x": "n/a", "returnOnEquity": float("nan")}) == \
    {"score": 0, "reasons": ["재무 데이터 없음"], "has_data": False}
assert analyst({}, 100) == {"score": 0, "reasons": ["애널리스트 데이터 없음"], "has_data": False}
# in-range values are data, not "missing" (Codex review)
nf = fundamental({"forwardPE": 25, "returnOnEquity": 0.1, "debtToEquity": 50, "revenueGrowth": 0.05})
assert nf["score"] == 0 and nf["has_data"] and len(nf["reasons"]) == 4, nf
na = analyst({"recommendationMean": 2.5, "targetMeanPrice": 110}, 100)
assert na["score"] == 0 and na["has_data"] and len(na["reasons"]) == 2, na
assert (verdict(5), verdict(2), verdict(1)) == ("매수 고려", "관망", "주의")
assert (verdict(3, technical_only=True), verdict(1, technical_only=True)) == ("매수 고려", "관망")
print("ok")
