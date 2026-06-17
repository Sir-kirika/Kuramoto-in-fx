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
    
    # Directional flag: +1 for bullish, -1 for bearish
    # direction_flag_series = np.sign(mean_real)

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
     # Real part of analytic signal (preserves sign of movement)
    real_part_df = normalized.apply(lambda x: np.real(hilbert(x)), axis=0)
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

    # def build_macro_force_vector(df, target_index, lookback='3D'):
    #     force_vector = []

    #     for t in target_index:
    #         window_start = t - pd.Timedelta(lookback)
    #         past_events = df.loc[(df.index > window_start) & (df.index <= t)]
    #         force_t = past_events["ImpactScore"].sum()
    #         force_vector.append(force_t)

    #     return pd.Series(force_vector, index=target_index)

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

    # position_series_macro = pd.Series(position_vector_macro, index=signal_series_macro.index)
    # Ensure direction_flag_series is aligned to signal_series

    
    # direction_flag_series_ = direction_flag_series.reindex(signal_series.index)
    direction_flag_series_macro = direction_flag_series.reindex(signal_series_macro.index)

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
    returns = price_series.diff().fillna(0)  # dollar change per bar

    dollar_gain_signed = returns * position_series_signed
    cumulative_dollar_gain_signed = dollar_gain_signed.cumsum()

    dollar_gain_macro_signed = returns * position_series_macro_signed
    cumulative_dollar_gain_macro_signed = dollar_gain_macro_signed.cumsum()

    # dollar_gain = returns * position_series
    # dollar_gain_macro = returns * position_series_macro

    # cumulative_dollar_gain = dollar_gain.cumsum()
    # cumulative_dollar_gain_macro = dollar_gain_macro.cumsum()

    if show_plots:
        # Final cumulative gain comparison
        print("Directional P&L:", cumulative_dollar_gain_signed.iloc[-1])
        # Trade counts by direction
        print("Bullish entries:", (position_series_signed == 1).sum())
        print("Bearish entries:", (position_series_signed == -1).sum())

        import matplotlib.pyplot as plt
        # plt.figure(figsize=(12, 5))
        # plt.plot(cumulative_dollar_gain_signed.index, cumulative_dollar_gain_signed, label="Price-Driven", color="blue")
        # plt.plot(cumulative_dollar_gain_macro_signed.index, cumulative_dollar_gain_macro_signed, label="Macro-Conditioned (Directional)", color="orange")
        # plt.title("Cumulative Return Comparison")
        # plt.xlabel("Time")
        # plt.ylabel("Growth")
        # # entry_times = position_series_macro_signed[position_series_macro_signed != 0].index
        # # entry_directions = position_series_macro_signed.loc[entry_times]
        # # for t, d in zip(entry_times, entry_directions):
        # #     plt.axvline(x=t, color="green" if d > 0 else "red", linestyle="--", alpha=0.3)
        # plt.legend()
        # plt.grid(True)
        # plt.tight_layout()
        # plt.show()

        # plt.figure(figsize=(14, 5))
        # # Plot asset price
        # plt.plot(price_df.index[sample_window:], price_df["XAUUSD"].iloc[sample_window:], label="XAUUSD Price", color="black")

        # # Herding signal times
        # herding_times = signal_series[signal_series == 1].index

        # for ts in herding_times:
        #     idx = price_df.index.get_loc(ts)
        #     if idx < sample_window:
        #         continue  # skip early edge cases

        #     # window_prices = price_df["XAUUSD"].iloc[idx - sample_window : idx]
        #     # slope = window_prices.diff().mean()

        #     arrow = "↑" if entry_direction[ts] > 0 else "↓"
        #     cala = "green" if entry_direction[ts] > 0 else "red"

        #     # arrow = "↑" if slope > 0 else "↓"
        #     # cala = "green" if slope > 0 else "red"
        #     price_now = price_df["XAUUSD"].iloc[idx]

        #     plt.scatter(ts, price_now, color=cala, zorder=5)
        #     plt.text(ts, price_now, arrow, fontsize=12, ha="center", va="bottom", color=cala)

        # plt.title("Herding Signals with Directional Bias Arrows")
        # plt.xlabel("Time")
        # plt.ylabel("Price")
        # plt.legend(["XAUUSD Price"])
        # plt.grid(True)
        # plt.tight_layout()
        # plt.show()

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

        axs[1].set_title("Herding Signals with Directional Bias")
        axs[1].set_xlabel("Time")
        axs[1].set_ylabel("Price")
        axs[1].legend(["XAUUSD Price"])
        axs[1].grid(True)

        plt.tight_layout()
        plt.show()

        
        
        entry_price = price_series[signal_series == 1]
        entry_macro = price_series[signal_series_macro == 1] 
        exit_mask = (signal_series == 0) & (signal_series.shift(1) == 1)
        exit_mask_m = (signal_series_macro == 0) & (signal_series_macro.shift(1) == 1)
        exit_price = price_series[exit_mask]  
        exit_macro = price_series[exit_mask_m]

        macro_entry_times = signal_series_macro[signal_series_macro == 1].index
        decay = pd.Timedelta('90min').total_seconds()
        contributing_news_times = []
        impact_news=[]

        for t in macro_entry_times:
            window_start = t - pd.Timedelta('1D')
            past_events = news_df.loc[(news_df.index > window_start) & (news_df.index <= t)]

            if past_events.empty:
                continue

            weights = np.exp(-(t - past_events.index).total_seconds().astype(float) / decay).to_numpy()
            impact = past_events["ImpactScore"].values * weights            
            
            arrow = "↑" if entry_direction[ts] > 0 else "↓"
            cala = "green" if entry_direction[ts] > 0 else "red"

            contributing = past_events[impact > 0]
            contributing_news_times.extend(contributing.index.tolist())
            impact_news.extend(past_events["ImpactScore"].values.tolist())

        plt.figure(figsize=(14, 6))
        plt.plot(price_series, label="Price", color="black")
        # plt.scatter(entry_price.index, entry_price.values, color="blue", label="Price Entry")
        plt.scatter(entry_macro.index, entry_macro.values, color="green", label="Macro Entry")
        # plt.scatter(exit_price.index, exit_price.values, color="orange", label="Price exit")
        # plt.scatter(exit_macro.index, exit_macro.values, color="red", label="Macro exit")
        # Add vertical lines for contributing news
        for ts in contributing_news_times:
            if ts in price_series.index:                
                cala = "red" if impact_news[contributing_news_times.index(ts)] > 1 else "orange"
                plt.axvline(x=ts, color=cala, linestyle="--", alpha=0.5)
                

        plt.title("Price, Entry Points, and Causal News Events")
        plt.xlabel("Time")
        plt.ylabel("Price")
        plt.legend()
        plt.grid(True)
        plt.tight_layout()
        plt.show()

        # import plotly.graph_objects as go

        # # Base price trace
        # fig = go.Figure()

        # fig.add_trace(go.Scatter(
        #     x=price_series.index,
        #     y=price_series.values,
        #     mode='lines',
        #     name='Price',
        #     line=dict(color='black')
        # ))

        # # Entry points
        # fig.add_trace(go.Scatter(
        #     x=entry_price.index,
        #     y=entry_price.values,
        #     mode='markers',
        #     name='Price Entry',
        #     marker=dict(color='blue')
        # ))

        # fig.add_trace(go.Scatter(
        #     x=entry_macro.index,
        #     y=entry_macro.values,
        #     mode='markers',
        #     name='Macro Entry',
        #     marker=dict(color='orange')
        # ))

        # # Vertical lines for contributing news
        # for ts in contributing_news_times:
        #     if ts in news_df.index:
        #         events_at_ts = news_df.loc[ts]
        #         if isinstance(events_at_ts, pd.Series):
        #             hover_text = events_at_ts["Name"]
        #         else:
        #             hover_text = "<br>".join(events_at_ts["Name"].tolist())

        #         fig.add_shape(
        #             type="line",
        #             x0=ts, x1=ts,
        #             y0=price_series.min(), y1=price_series.max(),
        #             line=dict(color="green", dash="dash", width=1),
        #         )
        #         fig.add_trace(go.Scatter(
        #             x=[ts],
        #             y=[price_series.max()],
        #             mode="markers",
        #             marker=dict(size=0.1, color="green"),
        #             name="News Event",
        #             hovertext=hover_text,
        #             hoverinfo="text"
        #         ))

        # fig.update_layout(
        #     title="Price, Entry Points, and Causal News Events",
        #     xaxis_title="Time",
        #     yaxis_title="Price",
        #     legend=dict(orientation="h"),
        #     height=600,
        #     hovermode="x unified"
        # )

        # fig.show()
    return (cumulative_dollar_gain_signed,cumulative_dollar_gain_macro_signed,position_series_signed,position_series_macro_signed)
    # return cumulative_dollar_gain, cumulative_dollar_gain_macro, position_series, position_series_macro

# # optimize_parameters(show_plots=True)
# optimize_parameters(threshold=0.6, sample_window=200, PRICE_CSV='market_data_PERIOD_H1.csv', show_plots=True)
optimize_parameters(threshold=0.7, sample_window=470, PRICE_CSV='market_data_PERIOD_H1.csv', show_plots=True , preprocessing='equalized')
import sys
sys.exit(0)  # Exit after running the test to avoid running the rest of the script
# --- END OF TEST FUNCTION ---
