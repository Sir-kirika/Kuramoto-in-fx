import pandas as pd
import numpy as np
from scipy.signal import hilbert
useRolling = False # Set to False for equalized normalization   
# === Parameters ===
PRICE_CSV = 'market_data_PERIOD_M15.csv'
window_size = 200
num_points = 20

# === Load Price Data ===
df = pd.read_csv(PRICE_CSV, parse_dates=["Time"], index_col="Time")
log_returns = np.log(df).diff().dropna()

# Normalize returns
rolling_mean = log_returns.rolling(20).mean()
rolling_std = log_returns.rolling(20).std()
equiled_std = log_returns.std()

normalized = ((log_returns - rolling_mean) / rolling_std) if useRolling else (log_returns / equiled_std)
normalized = normalized.dropna()

# Ensure enough data
needed_rows = window_size + num_points - 1
if len(normalized) < needed_rows:
    raise ValueError("Not enough rows in CSV for the selected window + num_points.")

# === Compute Kuramoto r(t) values ===
r_values = []

for t in range(num_points):
    window_slice = normalized.iloc[t : t + window_size]
    phase_list = []

    for col in window_slice.columns:
        signal = window_slice[col].values
        analytic = hilbert(signal)
        theta_t = np.angle(analytic[-1])  # last point
        phase_list.append(theta_t)

    r_t = np.abs(np.mean(np.exp(1j * np.array(phase_list))))
    r_values.append(r_t)
    print(f"r(t={t}) = {r_t:.6f}")

# Now r_values is directly comparable to MQL5 output
