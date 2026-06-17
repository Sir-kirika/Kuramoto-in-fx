import pandas as pd
import numpy as np
from scipy.signal import hilbert

def optimize_parameters(threshold=0.8, sample_window=200, PRICE_CSV='market_data_PERIOD_M30.csv',show_plots=False,preprocessing='rolling'):
    NEWS_CSV  = 'calendar-event-list.csv'
    # --- Load your asset price data ---
    price_df = pd.read_csv(PRICE_CSV, parse_dates=["Time"], index_col="Time")
    asset_columns = price_df.columns.tolist()  # e.g., ["XAUUSD", "EURUSD", ...]
    exit_buffer = 0.05  # hysteresis for exiting signal

    def compute_causal_phase(df, window=sample_window):
        phase_matrix = []
        phase_index = []

        for t in range(window, len(df)):
            window_slice = df.iloc[t - window : t]  # causal: up to t-1
            phase_row = []

            for col in df.columns:
                signal = window_slice[col].values
                analytic = hilbert(signal)
                theta_t = np.angle(analytic[-1])  # phase at t-1
                phase_row.append(theta_t)

            phase_matrix.append(phase_row)
            phase_index.append(df.index[t - 1])  # align with last point used

        return pd.DataFrame(phase_matrix, columns=df.columns, index=phase_index)

    # --- Preprocessing ---
    price_log = np.log(price_df)
    returns_df = price_log.diff().dropna()  
    if preprocessing == 'rolling':
        normalized = (returns_df - returns_df.rolling(20, min_periods=1).mean()) / returns_df.rolling(20, min_periods=1).std()
    elif preprocessing == 'equalized':
        mean = returns_df.mean()
        std = returns_df.std()
        normalized = (returns_df - mean) / std
    else:
        raise ValueError(f"Unknown preprocessing mode: {preprocessing}")

    normalized = normalized.dropna()
    phase_df = compute_causal_phase(normalized, window=sample_window)

    # Kuramoto-style synchrony
    r_empirical = np.abs(np.mean(np.exp(1j * phase_df.values), axis=1))
    synchrony_series = pd.Series(r_empirical, index=phase_df.index)   
    r_array = synchrony_series.values
    
    signal_vector = []
    in_herding = False

    for t in range(len(r_array)):
        if t == 0:
            signal_vector.append(0)
            continue

        rising = r_array[t] > r_array[t - 1]
        above_thresh = r_array[t] > threshold
        below_exit = r_array[t] < (threshold - exit_buffer)

        if not in_herding and above_thresh and rising:
            signal_vector.append(1)  # entry signal
            in_herding = True
        elif in_herding and below_exit:
            signal_vector.append(0)  # exit
            in_herding = False
        else:
            signal_vector.append(0)  # no change

    # Align signal with time index
    signal_series = pd.Series(signal_vector, index=synchrony_series.index)
    
    def causal_real_part(df, window):
        real_matrix = []
        index_list = []

        for t in range(window, len(df)):
            window_slice = df.iloc[t - window : t]  # causal window
            real_row = []

            for col in df.columns:
                signal = window_slice[col].values
                analytic = hilbert(signal)
                real_t = np.real(analytic[-1])  # real part at t-1
                real_row.append(real_t)

            real_matrix.append(real_row)
            index_list.append(df.index[t - 1])  # align with last point used

        return pd.DataFrame(real_matrix, columns=df.columns, index=index_list)

    real_part_df = causal_real_part(normalized, window=sample_window)
    mean_real = real_part_df.mean(axis=1)
    # Directional flag: +1 for bullish, -1 for bearish
    direction_flag_series = pd.Series(np.sign(mean_real), index=mean_real.index)
    # Align to signal_series index
    direction_flag_series = direction_flag_series.reindex(signal_series.index)

    entry_mask = (signal_series == 1)
    entry_direction = direction_flag_series[entry_mask]

    position_vector = []
    in_position = False

    for s in signal_series:
        if s == 1 and not in_position:
            position_vector.append(1)
            in_position = True
        elif s == 0 and in_position:
            position_vector.append(1)  # hold position
        else:
            position_vector.append(0)
            in_position = False

    # Align with time
    position_series = pd.Series(position_vector, index=signal_series.index)

    news_df = pd.read_csv(NEWS_CSV, parse_dates=["Start"], index_col="Start")

    event_map = {
        "NFP": ["Nonfarm", "Employment", "Payroll", "Unemployment"],
        "CPI": ["Consumer Price Index", "CPI", "Inflation"],
        "FOMC": ["FOMC", "Fed", "Minutes", "Rate", "Yellen", "Beige Book", "Chair"],
        "PMI": ["PMI", "Purchasing Managers", "Manufacturing", "ISM"],
        "Retail": ["Retail Sales", "Personal Spending", "Consumption"],
        "Housing": ["Housing", "Home Sales", "Building Permits"],
        "Energy": ["Crude Oil", "Baker Hughes", "EIA"],
        "Confidence": ["Consumer Confidence", "Sentiment"],
    }

    def classify_event(name):
        for tag, keywords in event_map.items():
            if any(kw.lower() in name.lower() for kw in keywords):
                return tag
        return "Other"

    news_df["EventType"] = news_df["Name"].apply(classify_event)


    impact_map = {"LOW": 0.5, "MEDIUM": 1.0, "HIGH": 2.0}
    news_df["ImpactScore"] = news_df["Impact"].map(impact_map)


    def build_macro_force_vector(df, target_index, decay_half_life='90min'):
        decay = pd.Timedelta(decay_half_life).total_seconds()
        force_vector = []

        for t in target_index:
            window_start = t - pd.Timedelta('1D')  # max window
            past_events = df.loc[(df.index > window_start) & (df.index <= t)]

            # Ensure weights are a NumPy array
            weights = np.exp(-(t - past_events.index).total_seconds().astype(float) / decay).to_numpy()
            force_t = np.sum(past_events["ImpactScore"].values * weights)
            force_vector.append(force_t)

        return pd.Series(force_vector, index=target_index)

    macro_force_series = build_macro_force_vector(news_df, synchrony_series.index)
    macro_thresh = macro_force_series.quantile(0.5)  # median force

    r_array = synchrony_series.values
    macro_array = macro_force_series.values
    signal_vector = []
    in_herding = False

    for t in range(len(r_array)):
        if t == 0:
            signal_vector.append(0)
            continue

        rising = r_array[t] > r_array[t - 1]
        above_thresh = r_array[t] > threshold
        below_exit = r_array[t] < (threshold - exit_buffer)
        macro_ok = macro_array[t] > macro_thresh

        if not in_herding and above_thresh and rising and macro_ok:
            signal_vector.append(1)  # entry signal
            in_herding = True
        elif in_herding and below_exit:
            signal_vector.append(0)  # exit
            in_herding = False
        else:
            signal_vector.append(0)  # no change

    signal_series_macro = pd.Series(signal_vector, index=synchrony_series.index)


    position_vector = []
    in_position = False

    for s in signal_series:
        if s == 1 and not in_position:
            position_vector.append(1)
            in_position = True
        elif s == 0 and in_position:
            position_vector.append(1)
        else:
            position_vector.append(0)
            in_position = False

    position_series = pd.Series(position_vector, index=signal_series.index)

    position_vector_macro = []
    in_position = False

    for s in signal_series_macro:
        if s == 1 and not in_position:
            position_vector_macro.append(1)
            in_position = True
        elif s == 0 and in_position:
            position_vector_macro.append(1)
        else:
            position_vector_macro.append(0)
            in_position = False

    direction_flag_series_macro = direction_flag_series.reindex(signal_series_macro.index)

    def extract_trades(signal_series, direction_series, price_series):
        trades = []
        in_trade = False
        entry_time = None
        entry_price = None
        direction = None

        for t in signal_series.index:
            signal = signal_series[t]
            price = price_series[t]

            if signal == 1 and not in_trade:
                # Entry
                entry_time = t
                entry_price = price
                direction = direction_series[t]
                in_trade = True

            elif signal == 0 and in_trade:
                # Exit
                exit_time = t
                exit_price = price
                gain = (exit_price - entry_price) * direction

                trades.append({
                    "entry_time": entry_time,
                    "exit_time": exit_time,
                    "direction": direction,
                    "entry_price": entry_price,
                    "exit_price": exit_price,
                    "gain": gain
                })

                in_trade = False

        return trades
    
    trades = extract_trades(signal_series, direction_flag_series, price_df["XAUUSD"])
    # cumulative_dollar_gain_signed = np.cumsum([t["gain"] for t in trades])
    trades_macro = extract_trades(signal_series_macro, direction_flag_series_macro, price_df["XAUUSD"])
    # cumulative_dollar_gain_macro_signed = np.cumsum([t["gain"] for t in trades_macro])
    cumulative_dollar_gain_signed = pd.Series(
        np.cumsum([t["gain"] for t in trades]),
        index=[t["exit_time"] for t in trades]
    )

    cumulative_dollar_gain_macro_signed = pd.Series(
        np.cumsum([t["gain"] for t in trades_macro]),
        index=[t["exit_time"] for t in trades_macro]
    )

    # Then apply mask safely
    entry_mask_ = (signal_series == 1)
    entry_direction_ = direction_flag_series[entry_mask_]
    entry_mask_macro = (signal_series_macro == 1)
    entry_direction_macro = direction_flag_series_macro[entry_mask_macro]
    
    position_series_signed = pd.Series(0, index=signal_series.index)
    position_series_signed[entry_mask_] = entry_direction_
    position_series_macro_signed = pd.Series(0, index=signal_series_macro.index)
    position_series_macro_signed[entry_mask_macro] = entry_direction_macro    
   
    price_series = price_df["XAUUSD"].reindex(synchrony_series.index)
    # returns = price_series.diff().fillna(0)  # dollar change per bar

    # dollar_gain_signed = returns * position_series_signed
    # cumulative_dollar_gain_signed = dollar_gain_signed.cumsum()

    # dollar_gain_macro_signed = returns * position_series_macro_signed
    # cumulative_dollar_gain_macro_signed = dollar_gain_macro_signed.cumsum()
    
    
    if show_plots:
        # Final cumulative gain comparison
        print("Directional P&L:", cumulative_dollar_gain_signed.iloc[-1])
        # Trade counts by direction
        print("Bullish entries:", (position_series_signed == 1).sum())
        print("Bearish entries:", (position_series_signed == -1).sum())

        buy_trades = [t for t in trades if t["direction"] == 1]
        sell_trades = [t for t in trades if t["direction"] == -1]
        buy_trades_macro = [t for t in trades_macro if t["direction"] == 1]
        sell_trades_macro = [t for t in trades_macro if t["direction"] == -1]

        buy_wins = sum(t["gain"] > 0 for t in buy_trades)
        sell_wins = sum(t["gain"] > 0 for t in sell_trades)
        buy_wins_macro = sum(t["gain"] > 0 for t in buy_trades_macro)
        sell_wins_macro = sum(t["gain"] > 0 for t in sell_trades_macro)

        print(f"Buy trades: {len(buy_trades)} | Buy wins: {buy_wins} Buy trades_M: {len(buy_trades_macro)} | Buy wins_m: {buy_wins_macro}")
        print(f"Sell trades: {len(sell_trades)} | Sell wins: {sell_wins} Sell trades_m: {len(sell_trades_macro)} | Sell wins_m: {sell_wins_macro}")

        import matplotlib.pyplot as plt
        fig, axs = plt.subplots(2, 1, figsize=(14, 10), sharex=True)
        # --- Subplot 1: Cumulative Gains ---
        axs[0].plot(cumulative_dollar_gain_signed.index, cumulative_dollar_gain_signed, label="Price-Driven", color="blue")
        axs[0].plot(cumulative_dollar_gain_macro_signed.index, cumulative_dollar_gain_macro_signed, label="Macro-Conditioned (Directional)", color="orange")
        axs[0].set_title("Cumulative Return Comparison")
        axs[0].set_ylabel("Growth")
        axs[0].legend()
        axs[0].grid(True)

        # --- Subplot 2: Price with Directional Entries ---
        axs[1].plot(price_df.index[sample_window:], price_df["XAUUSD"].iloc[sample_window:], label="XAUUSD Price", color="black")

        # Overlay directional entries
        entry_mask = position_series_signed != 0
        entry_times = position_series_signed[entry_mask].index
        entry_directions = position_series_signed[entry_mask]

        for t, d in zip(entry_times, entry_directions):
            color = "green" if d > 0 else "red"
            marker = "^" if d > 0 else "v"
            price_at_t = price_df.loc[t, "XAUUSD"]
            axs[1].scatter(t, price_at_t, color=color, marker=marker, s=60, zorder=5)
        for trade in trades:
            entry_t = trade["entry_time"]
            exit_t = trade["exit_time"]
            entry_p = trade["entry_price"]
            exit_p = trade["exit_price"]
            direction = trade["direction"]

            color = "green" if direction > 0 else "red"
            linestyle = "dotted"
            dx = exit_t - entry_t
            dy = exit_p - entry_p

            axs[1].annotate(
                "", xy=(exit_t, exit_p), xytext=(entry_t, entry_p),
                arrowprops=dict(arrowstyle="->", color=color, linestyle=linestyle, lw=1.5)
            )


        axs[1].set_title("Herding Signals with Directional Bias")
        axs[1].set_xlabel("Time")
        axs[1].set_ylabel("Price")
        axs[1].legend(["XAUUSD Price"])
        axs[1].grid(True)

        plt.tight_layout()
        plt.show()        
        
        # entry_price = price_series[signal_series == 1]
        # entry_macro = price_series[signal_series_macro == 1] 
        # exit_mask = (signal_series == 0) & (signal_series.shift(1) == 1)
        # exit_mask_m = (signal_series_macro == 0) & (signal_series_macro.shift(1) == 1)
        # exit_price = price_series[exit_mask]  
        # exit_macro = price_series[exit_mask_m]

        # macro_entry_times = signal_series_macro[signal_series_macro == 1].index
        # decay = pd.Timedelta('90min').total_seconds()
        # contributing_news_times = []
        # impact_news=[]

        # for t in macro_entry_times:
        #     window_start = t - pd.Timedelta('1D')
        #     past_events = news_df.loc[(news_df.index > window_start) & (news_df.index <= t)]

        #     if past_events.empty:
        #         continue

        #     weights = np.exp(-(t - past_events.index).total_seconds().astype(float) / decay).to_numpy()
        #     impact = past_events["ImpactScore"].values * weights            
            
        #     arrow = "↑" if entry_direction[ts] > 0 else "↓"
        #     cala = "green" if entry_direction[ts] > 0 else "red"

        #     contributing = past_events[impact > 0]
        #     contributing_news_times.extend(contributing.index.tolist())
        #     impact_news.extend(past_events["ImpactScore"].values.tolist())

        # plt.figure(figsize=(14, 6))
        # plt.plot(price_series, label="Price", color="black")
        # # plt.scatter(entry_price.index, entry_price.values, color="blue", label="Price Entry")
        # plt.scatter(entry_macro.index, entry_macro.values, color="green", label="Macro Entry")
        # for ts in contributing_news_times:
        #     if ts in price_series.index:                
        #         cala = "red" if impact_news[contributing_news_times.index(ts)] > 1 else "orange"
        #         plt.axvline(x=ts, color=cala, linestyle="--", alpha=0.5)
        # for trade in trades:
        #     entry_t = trade["entry_time"]
        #     exit_t = trade["exit_time"]
        #     entry_p = trade["entry_price"]
        #     exit_p = trade["exit_price"]
        #     direction = trade["direction"]

        #     color = "green" if direction > 0 else "red"
        #     linestyle = "dotted"
        #     dx = exit_t - entry_t
        #     dy = exit_p - entry_p

        #     axs[1].annotate(
        #         "", xy=(exit_t, exit_p), xytext=(entry_t, entry_p),
        #         arrowprops=dict(arrowstyle="->", color=color, linestyle=linestyle, lw=1.5)
        #     )
              

        # plt.title("Price, Entry Points, and Causal News Events")
        # plt.xlabel("Time")
        # plt.ylabel("Price")
        # plt.legend()
        # plt.grid(True)
        # plt.tight_layout()
        # plt.show()

    return (cumulative_dollar_gain_signed,cumulative_dollar_gain_macro_signed,position_series_signed,position_series_macro_signed)

# # optimize_parameters(show_plots=True)
# optimize_parameters(threshold=0.6, sample_window=200, PRICE_CSV='market_data_PERIOD_H1.csv', show_plots=True)
optimize_parameters(threshold=0.7, sample_window=470, PRICE_CSV='market_data_PERIOD_H4.csv', show_plots=True , preprocessing='equalized')

