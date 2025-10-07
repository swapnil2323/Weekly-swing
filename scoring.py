DEFAULT_WEIGHTS = {
    'trend_ok': 1.5,
    'monthly_breakout': 2.0,
    'vol_ok': 2.0,
    'rsi_ok': 1.0,
    'macd_ok': 1.0,
    'node_ok': 1.0
}

def score_candidate(flags, weights=None):
    if weights is None:
        weights = DEFAULT_WEIGHTS
    total = sum(weights.values())
    score = sum(weights[k] for k in weights if flags.get(k))
    confidence = round(score / total * 100, 2)
    reasons = [k for k in weights if flags.get(k)]
    return {'confidence': confidence, 'reasons': reasons}
