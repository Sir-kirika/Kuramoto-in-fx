# Kuramoto Synchronization Analysis of XAUUSD Using USD Foreign Exchange Markets

## Introduction

This project explores whether collective trader behavior can be detected through synchronization dynamics across foreign exchange markets and gold. The central idea is that markets are not merely collections of independent traders making isolated decisions. Instead, they behave as complex adaptive systems where participants continuously react to one another, to macroeconomic information, and to changing expectations about the future.

Periods of strong market movement often appear to coincide with moments when a large number of participants begin thinking and acting in similar ways. These moments are commonly associated with fear, greed, panic, euphoria, risk-on behavior, or risk-off behavior. Rather than attempting to identify these psychological states directly, this project attempts to measure them indirectly through synchronization.

The objective is to determine whether synchronization among major USD-related assets contains useful information about the behavior of XAUUSD. If synchronization can be measured reliably, it may provide insight into when traders are acting independently and when they are acting collectively.

The project is intended as both a research exercise in complex systems theory and a practical investigation into market structure.

---

# Project Goal

The primary goal is to measure the degree of coordination across multiple USD-related financial instruments and investigate whether that coordination can be used to identify meaningful market regimes.

The project does not attempt to predict price directly. Instead, it attempts to measure the current state of the market.

A highly synchronized market may indicate that participants are responding similarly to information and that a dominant narrative has emerged. A poorly synchronized market may indicate uncertainty, disagreement, fragmented liquidity, or the absence of a dominant theme.

By monitoring synchronization over time, it may be possible to identify periods where collective behavior becomes unusually strong and use those periods as trading opportunities.

---

# Market Universe

The project focuses on assets that are directly connected to the US Dollar.

The current asset universe consists of:

- XAUUSD
- EURUSD
- USDJPY
- GBPUSD
- AUDUSD
- USDCAD
- USDCHF
- NZDUSD

These instruments were selected because together they represent a significant portion of global USD-related trading activity.

Since XAUUSD is strongly influenced by USD strength, interest rate expectations, inflation expectations, and risk sentiment, it serves as a useful target instrument for synchronization analysis.

---

# Data Sources

The project relies on two primary datasets.

The first dataset contains historical hourly market prices exported from MetaTrader 5.

The structure is:

```csv
Time,XAUUSD,EURUSD,USDJPY,GBPUSD,AUDUSD,USDCAD,USDCHF,NZDUSD
```

The data begins in 2017 and extends to the present.

The second dataset contains historical economic calendar events.

The structure is:

```csv
Id,Start,Name,Impact,Currency
```

Each event contains:

- Timestamp
- Event Name
- Impact Classification
- Currency

Examples include:

- FOMC Minutes
- CPI Releases
- NFP Reports
- Employment Statistics
- ISM Reports
- PMI Reports

These events provide a mechanism for studying the relationship between external information shocks and synchronization.

---

# Theoretical Foundation

The project is inspired by the Kuramoto Model, a mathematical framework developed to study synchronization in systems of interacting oscillators.

The classical Kuramoto model describes a collection of oscillators, each with its own natural frequency. These oscillators influence one another through coupling.

When coupling is weak, each oscillator behaves independently.

When coupling becomes sufficiently strong, oscillators begin synchronizing and eventually move together as a coherent system.

Examples of synchronization include:

- Fireflies flashing together
- Neural firing patterns
- Power grid oscillations
- Biological rhythms

Financial markets are not physical oscillators in the traditional sense. However, market returns often display cyclical behavior and can be represented using phase dynamics.

The hypothesis of this project is that trader behavior may create synchronization patterns similar to those observed in natural systems.

---

# Transforming Prices into Oscillators

Raw prices are not suitable for synchronization analysis because they contain long-term trends and non-stationary behavior.

The first step is therefore to convert prices into logarithmic returns.

For each asset:

```math
r_t = \ln(P_t) - \ln(P_{t-1})
```

This transformation focuses attention on movement rather than absolute price level.

Returns become the primary signal used throughout the project.

---

# Hilbert Transform and Phase Extraction

The Kuramoto framework requires each asset to be represented as an oscillator with a phase.

To obtain this representation, the Hilbert Transform is applied to each return series.

The Hilbert Transform produces an analytic signal:

```math
z(t) = x(t) + iH(x(t))
```

where:

- x(t) is the original return series
- H(x(t)) is the Hilbert Transform

From this analytic signal, the instantaneous phase can be extracted:

```math
\theta(t)=\arg(z(t))
```

The phase is then unwrapped to create a continuous trajectory through time.

Each asset now possesses a phase:

```math
\theta_i(t)
```

which evolves as market conditions change.

At every moment, the entire market can be represented as a collection of phases moving around the unit circle.

---

# Measuring Market Synchronization

Once phases have been extracted, synchronization can be quantified using the Kuramoto Order Parameter.

The order parameter is defined as:

```math
R(t)e^{i\psi(t)}
=
\frac{1}{N}
\sum_{j=1}^{N}
e^{i\theta_j(t)}
```

The quantity of interest is:

```math
r(t)=|R(t)|
```

which ranges between 0 and 1.

A value close to 0 indicates that phases are widely dispersed.

A value close to 1 indicates that phases are clustered together.

In practical terms:

| r(t) | Interpretation |
|--------|--------|
| 0.0 | No synchronization |
| 0.2 | Weak coordination |
| 0.5 | Moderate coordination |
| 0.8 | Strong coordination |
| 1.0 | Perfect synchronization |

Within the context of this project, r(t) is interpreted as a measure of collective market agreement.

---

# Synchronization as Market Psychology

The central assumption of the project is that synchronization provides an indirect measurement of trader psychology.

Periods of low synchronization may indicate:

- Conflicting market narratives
- Uncertainty
- Mixed positioning
- Fragmented participation

Periods of high synchronization may indicate:

- Strong consensus
- Fear
- Greed
- Panic
- Aggressive positioning
- Trend reinforcement

This interpretation transforms synchronization from a mathematical quantity into a behavioral metric.

Rather than asking whether traders are fearful or greedy, the project asks whether traders are behaving similarly.

---

# Signal Generation

The first trading application is intentionally simple.

A rolling average of synchronization is computed to reduce noise.

Historical percentiles are then used to define synchronization regimes.

When synchronization rises above a high threshold, an entry signal is generated.

When synchronization falls below a lower threshold, an exit signal is generated.

This creates a regime-based framework where trades are triggered by changes in collective behavior rather than traditional technical indicators.

The philosophy behind this approach is that market behavior becomes most informative when participants begin acting together.

---

# Visualization

Visualization plays an important role in understanding synchronization dynamics.

Several plots are currently produced.

The first displays XAUUSD price alongside synchronization-based entry and exit signals.

The second displays the synchronization series itself.

These visualizations allow direct comparison between market movement and collective behavior.

Future visualizations may include phase-space representations, pairwise phase differences, network graphs, and synchronization heatmaps.

---

# News as External Forcing

A major extension of the project involves incorporating economic news.

Macroeconomic events act as external information shocks that influence trader expectations.

Examples include:

- FOMC announcements
- CPI releases
- Employment reports
- GDP data
- PMI surveys

One of the key research questions is whether synchronization increases immediately after important news releases.

If synchronization consistently rises following major events, it would suggest that macroeconomic information acts as a forcing mechanism that aligns trader behavior.

This idea closely mirrors the concept of external forcing in the generalized Kuramoto framework.

---

# Current Findings

The current implementation successfully computes synchronization directly from historical market data.

Importantly, synchronization is measured from observed market behavior rather than simulated dynamics.

This distinction is critical.

At the present stage, the objective is not to fit a Kuramoto model to the data.

The objective is to determine whether synchronization already exists within the data and whether it contains useful information.

Only after the observed synchronization has been validated will more sophisticated modeling approaches be considered.

---

# Research Principles

A strict no-lookahead policy governs the project.

Every calculation must use only information available at the current time.

Future data must never influence:

- Synchronization measurements
- Signal generation
- Threshold calculations
- Backtesting decisions

This principle is essential because the ultimate objective is to understand whether synchronization can provide actionable information under realistic trading conditions.

Any edge that depends on future information is not a real edge.

---

# Future Research Directions

Several promising research paths remain open.

The first involves pairwise phase analysis. Studying phase differences between assets may reveal leadership relationships within the market.

The second involves network analysis. Assets can be represented as nodes connected through synchronization relationships. Changes in network structure may reveal transitions between market regimes.

The third involves integrating economic news directly into the synchronization framework. This would allow comparison between endogenous synchronization and synchronization induced by external information.

The final stage may involve predictive models that use synchronization metrics, volatility measures, and news variables as inputs. These models would attempt to determine whether synchronization contains predictive information about future XAUUSD behavior.

---

# Conclusion

This project attempts to study financial markets through the lens of synchronization theory rather than conventional technical analysis.

Instead of focusing solely on price, the project focuses on collective behavior.

By treating assets as interacting oscillators and measuring their degree of alignment, the framework seeks to quantify market coordination, consensus, and the emergence of dominant narratives.

Whether synchronization ultimately proves predictive remains an open question. However, even if predictive power is limited, synchronization provides a unique perspective on market structure and trader behavior that is rarely explored in traditional trading research.

The project therefore represents an investigation into both market dynamics and the broader application of complex systems theory to finance.