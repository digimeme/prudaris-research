"""Generate an invented mortgage monitoring experiment without reading input files."""

import numpy as np
import pandas as pd


FEATURES = ["payment_burden", "equity_buffer", "arrears_count", "reserve_months"]
COHORTS = [
    ("development", "2000-01", 24, 9600, 0),
    ("validation", "2003-01", 6, 3600, 1),
    ("test", "2005-01", 6, 4800, 2),
]


def simulate(seed=48713):
    """Draw one forecast origin per invented loan, with a known twelve-month outcome."""
    rng = np.random.default_rng(seed)
    draws = []
    for split, start, months, size, shift in COHORTS:
        origins = pd.period_range(start, periods=months, freq="M")
        origin = origins[rng.integers(0, months, size=size)]
        burden = rng.integers(12, 59, size=size) + 2 * shift
        equity = rng.integers(-12, 53, size=size) - 3 * shift
        arrears = rng.choice([0, 1, 2, 3], size=size, p=[0.68, 0.22, 0.08, 0.02])
        reserves = rng.integers(0, 17, size=size)
        # This is an invented twelve-month probability law, chosen for this demonstration.
        log_odds = (-3.4 + 0.047 * (burden - 35) - 0.028 * (equity - 19)
                    + 0.86 * arrears - 0.09 * (reserves - 7)
                    + 1.15 * ((burden >= 49) & (equity <= 8)) + 0.13 * shift)
        probability = 1 / (1 + np.exp(-log_odds))
        observed = (rng.random(size) < probability).astype(int)
        frame = pd.DataFrame(dict(zip(FEATURES, [burden, equity, arrears, reserves])), dtype=float)
        for name, frequency in zip(FEATURES, [0.025, 0.035, 0.012, 0.055]):
            frame.loc[rng.random(size) < frequency, name] = np.nan
        frame["synthetic_id"] = [f"SIM-{split[0].upper()}-{i + 1:05d}" for i in range(size)]
        frame["cohort"] = split
        frame["origin"] = origin.astype(str)
        frame["outcome_window_end"] = (origin + 12).astype(str)
        frame["observed"] = observed
        draws.append(frame)
    return pd.concat(draws, ignore_index=True)
