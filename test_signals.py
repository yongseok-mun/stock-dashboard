import numpy as np
import pandas as pd

from signals import score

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
print("ok")
