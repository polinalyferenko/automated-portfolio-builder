# Financial justification

The written reasoning for each strategy, taken from the notebook (`notebooks/portfolio_builder.ipynb`). Figures quoted in the text come from runs on the example ticker file used during development; running the code on a different ticker file produces different numbers.

## Client A — Growth

### Why our Portfolio A strategy makes financial sense

We designed Portfolio A for a client willing to accept more risk in pursuit of higher growth. We first remove stocks that do not meet the assignment’s eligibility and other rules that were mentioned. For each remaining stock, we estimate beta from daily CAD returns over the trailing year, comparing the stock with the S&P 500 valued in CAD. Beta measures how sensitive a stock’s past returns have been to market movements. For comparison a beta above 1 has historically moved more than the market, while a beta below 1 has moved less. We combine beta with the previous year’s price return, giving both measures equal importance after scaling them. This favours stocks that have recently performed well and have shown greater market sensitivity, which fits a higher risk objective, although neither measure guarantees future returns.

We decided to focus on Technology stocks (falling back to Communication Services just in case there are not enough), because the recent events (NVDIA, AI not profitable, etc) made us believe that the tech stocks are now unstable, volatile, and undervalued - perfect for high risk portfolio. 

The choice of period to track beta and returns is also not random. We deliberately chose these dates because using too much data can pollute our results, especially for technology stocks, as tech company 5 years ago (the window that yahoo finance tracks beta from) can be different companies, producing different products as compared to now. On the other hand, taking not enough data can also distort our results, so we believe that 1 year is an optimal window for tech stoks. 

We selected up to five of the highest scoring eligible stocks in Technology and Communication Services for a growth allocation of up to 40%. We select the rest from other sectors. Within those groups, higher scores receive larger starting weights, subject to a 15% limit for any one stock and a 40% limit for any one sector. These limits reduce the chance that one company or sector dominates the portfolio while keeping the growth oriented allocation. We convert USD holdings to CAD for portfolio values and fees  and are using fractional shares to invest close to the budget.

### What the evidence is

To test whether our weighting rule supports a higher-growth mandate, we compare our score-weighted portfolio against an equal-weight portfolio holding the exact same 15 stocks in CAD over the trailing one-year window. On the example ticker file, the score-weighted strategy achieved a higher historical return (see below). This trade-off matches Client A's mandate to pursue higher expected return while accepting larger short-term swings. When the notebook is run on the supplied tickers.csv, the comparison table updates automatically to show the exact figures for that universe. Because our scores rely on beta and returns from this same trailing period, the comparison serves as an in-sample illustration of our weighting rule rather than a guarantee of future results.


### What could go wrong

Our method can perform poorly if the market turns against higher-beta or recently strong stocks. Beta and past returns describe the period used to calculate them; neither guarantees future performance, and recent winners can reverse. Stocks can also become more correlated during a market decline, so holding several companies does not remove broad market risk. The sector and individual-stock limits reduce concentration, but they do not prevent losses, and the growth allocation can still make the portfolio sensitive to changes in technology valuations.

Because we hold Canadian and U.S. stocks, changes in the USD/CAD exchange rate can raise or lower the CAD value of U.S. holdings even when their USD prices do not change. Our historical comparison covers a limited period and ignores dividends as required by the assignment, so it may not represent other market conditions or total investor experience.

## Client A — Equal-weight comparison

We compare our score weighted portfolio with an equal weight portfolio containing exactly the same selected stocks. Both use CAD values and the same historical period. The equal weight portfolio starts at 1/n per stock, while our strategy uses the score based starting weights.

Using the November 25–26 sample for the portfolio we got a historical price return of 51.90% for our score-weighted portfolio and 47.32% for the equal weight portfolio. Daily volatility was 1.18 for our portfolio and 1.07 for equal weighting. This is 4.58 percentage points more historical price return alongside 0.11 percentage points more volatility for the score weighted portfolio. The comparison period was November 27, 2025 to November 27, 2026. As was mentioned above, we deliberately chose these dates because using too much data can pollute our results, especially for technology stocks, on which we focus the most here. On the other hand, taking not enough data can also distort our results, so we believe that 1 year is an optimal window. 

Both portfolios use the same selected stocks, CAD prices, and fixed starting shares with no rebalancing  weights drift as prices change. Because our scores use beta and returns measured over this same period, this is a historical illustration of the weighting choice, not an out of sample test or a forecast. We use price returns and exclude dividends where needed.

## Client B — Low Risk ("Holy Grail" diversification)

### Why these stocks?
Client B wants a portfolio with small daily changes in value. We measure those changes in Canadian dollars, so we convert US stock prices to CAD using daily exchange rates. We use Ray Dalio’s Holy Grail idea. If stocks do not all rise and fall together, holding them together can reduce portfolio risk. This is the idea of diversification we learned in class.

We start with the three stocks with the lowest daily volatility and build a separate portfolio from each one. We add one stock at a time. We first check how much we can invest without going over the stock or sector limits. When two choices allow us to invest the same amount, we choose the stock that gives the whole portfolio smaller daily swings, assuming equal starting weights.

### How much do we invest? 
For each group of 10–20 stocks that meets the rules, we try two ways to split the money. The first starts with equal amounts in each stock. The second gives more money to stocks with smaller daily swings. This is called inverse-volatility weighting, which is a way to adjust each stocks's weight more reasonably. In both cases, we invest at most 15% in one stock and 40% in one sector. We keep the portfolio with the lowest historical daily volatility we find. We then check whether replacing a single stock can lower it further.

For the competition, we use the November 27, 2026 closing prices to calculate how many shares to buy. The CAD 750,000 budget covers both the shares and the purchase fees.

### What evidence do we use? 
With the example ticker file, we selected 10 stocks from 35 usable stocks. We compared their daily CAD returns over 255 days from October 1, 2025 to September 30, 2026. The average correlation between pairs of selected stocks was 0.064, which indicates the stocks did not move closely together on average
In this example, the program chose inverse-volatility weights. We compared our portfolio with one that started with 10% in each of the same 10 stocks. Both kept their shares fixed. Our portfolio had lower daily volatility (0.604% versus 0.723%) and earned a lower return over the period (21.080% versus 22.306%). This trade off fits Client B’s goal because smaller daily swings matter more to this client than a higher return.

### What could go wrong? 
We used the same data to choose the portfolio and test it. During the competition, stocks that moved differently in the past may fall together. Exchange rates can also affect the result. If the US dollar gets weaker, a US stock can lose value in CAD even if its US price stays the same.

## Client B — Equal-weight comparison

We compare our Holy Grail low-risk portfolio with an equal-weight portfolio containing exactly the same selected stocks. Both use CAD values and the same historical period. The equal-weight portfolio starts at 1/n per stock (10% each across 10 stocks), while our strategy uses inverse-volatility starting weights after applying the 15% individual stock and 40% sector caps.

Using the example ticker sample, we got a daily CAD volatility of 0.604% for our Holy Grail portfolio and 0.723% for the equal-weight portfolio. Historical price return over the same period was 21.08% for our portfolio and 22.31% for equal weighting. This is 0.1185 percentage points lower daily volatility (about a 16.5% reduction in daily risk) alongside 1.23 percentage points less historical price return for the Holy Grail portfolio, which fits Client B's mandate to prioritize the lowest possible volatility. The comparison period was October 1, 2025 to September 30, 2026, matching the full one-year eligibility window so every candidate stock is evaluated on the same common trading dates with enough history to capture stable correlations and volatility without being distorted by outdated market regimes.

Both portfolios use the same selected stocks, CAD prices, and fixed starting shares with no rebalancing, so weights drift as prices change. Because our stock selection and inverse-volatility weights are computed over this same period, this is a historical illustration of the weighting choice rather than an out-of-sample test or a forecast. We use price returns and exclude dividends as required by the assignment.
