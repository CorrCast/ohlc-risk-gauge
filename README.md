# OHLC Risk Gauge

Does a quiet trading day identify a lower-risk session tomorrow? This study reproduces an Excel filter on SPY, QQQ and Tesla, then tests the risk label against the next session’s realized return.

![Daily volatility was lower on invested days for SPY and QQQ and higher for Tesla](volatility.svg)

**The answer depends on the asset.** For SPY, daily volatility was 1.22% during invested sessions and 1.38% during skipped sessions. QQQ showed a smaller difference in the same direction. Tesla reversed the pattern at 4.33% versus 4.01%. These are sample standard deviations of underlying close-to-close returns, including the returns the strategy skipped.

## How the signal works

1. Compare today’s open, high, low and close with their respective values one trading day earlier.
2. Add the four absolute price changes. The result measures movement in dollars and ignores direction.
3. Compare that score with the median of the five most recent scores, including today. The workbook column labeled “Average” uses MEDIAN.
4. If the score is strictly below the median, take the next close-to-close return. Otherwise hold cash. Ties stay in cash.

For example, scores of 8, 12, 10, 6 and 7 have a median of 8. The latest score of 7 switches exposure on for the following interval. A score of 8 would keep the strategy flat. With five distinct scores only the lowest two qualify. This helps explain exposure near 40%.

## Historical results

Each instrument starts at 100 and is tested independently. SPY and TSLA run from August 23, 2019 to August 16, 2024. QQQ runs from August 29, 2019 to August 22, 2024. Each test covers 1,253 returns.

| Asset | Invested sessions | Exposure | Gauge return | Passive return | Gauge max drawdown | Passive max drawdown |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| SPY | 494 | 39.43% | +75.89% | +94.60% | −25.66% | −34.10% |
| QQQ | 499 | 39.82% | +9.54% | +152.69% | −26.62% | −35.62% |
| TSLA | 487 | 38.87% | +148.25% | +1,433.49% | −58.01% | −73.63% |

The gauge reduced maximum drawdown in all three tests and gave up return in each. Spending roughly 60% of sessions in cash can itself reduce drawdown. Tesla illustrates why lower portfolio drawdown alone cannot establish that the filter predicts quieter days.

## Model review

The Python replay checked 3,762 scores, rolling medians and pairs of index levels plus 3,759 filtered returns against the saved Excel results. The first score is zero and the initial index level is set on the fifth price observation. QQQ has one extra price row on August 23, 2024 without index formulas, excluded here.

These are in-sample price returns using Close. Dividends, cash interest, costs and slippage are excluded. The simulation assumes execution at the same close used to finish the signal. The price history has not been independently verified. The next test would compare the gauge with randomized schedules holding the same number of sessions on unseen data.

## Reproduce the calculations

Download [gauge.py](gauge.py) and run with Python 3.10 or later.

```bash
python -m pip install numpy pandas matplotlib openpyxl XlsxWriter
python gauge.py
```

The default run uses synthetic prices. For local data, run `python gauge.py "prices.xlsx"`. Use three worksheets named SPY, QQQ and TSLA with ascending Excel dates in the first column and numeric Open, High, Low and Close columns. The original 17-column workbook layout with cached formulas also activates the replication checks. The source workbook stays private.

Each run replaces three files in the working directory.

| File | Contents |
| --- | --- |
| Risk_Gauge_Review.xlsx | Summary, dashboard and three session histories. Signal is the closing decision and Held is the exposure that earned that row’s return. |
| risk_gauge.png | Growth and drawdown comparisons for each instrument |
| summary.csv | Exposure, price returns, maximum drawdowns and daily volatility by exposure state |
