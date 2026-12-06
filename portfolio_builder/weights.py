"""Weight caps: at most 15% in any stock and 40% in any sector."""
from . import config


def cap_weights(df, cap=config.MAX_STOCK_WEIGHT, tolerance=config.TOLERANCE):
    """Cap every stock at `cap` and hand the excess to the stocks still below the cap."""
    while (df["Weight"] > cap + tolerance).any():
        excess = 0
        for ticker in df.index:
            if df.loc[ticker, "Weight"] > cap:
                excess = excess + (df.loc[ticker, "Weight"] - cap)
                df.loc[ticker, "Weight"] = cap

        not_capped = df[df["Weight"] < cap]
        if len(not_capped) == 0:
            break
        for ticker in not_capped.index:
            df.loc[ticker, "Weight"] = df.loc[ticker, "Weight"] + excess / len(not_capped)

    return df


def cap_sectors(df, cap=config.MAX_SECTOR_WEIGHT, stock_cap=config.MAX_STOCK_WEIGHT,
                tolerance=config.TOLERANCE):
    """Scale down any sector above `cap` and redistribute the excess to under-weight sectors."""
    tries = 0
    while (df.groupby("Sector")["Weight"].sum() > cap + tolerance).any() and tries < 50:
        tries = tries + 1
        sector_weights = df.groupby("Sector")["Weight"].sum()
        excess = 0

        for sec in sector_weights.index:
            if sector_weights[sec] > cap:
                excess = excess + (sector_weights[sec] - cap)
                mask = df["Sector"] == sec
                df.loc[mask, "Weight"] = df.loc[mask, "Weight"] * (cap / sector_weights[sec])

        under_sectors = sector_weights[sector_weights < cap - tolerance].index
        not_capped = df[df["Sector"].isin(under_sectors) & (df["Weight"] < stock_cap - tolerance)]
        if len(not_capped) == 0:
            break

        for ticker in not_capped.index:
            df.loc[ticker, "Weight"] = df.loc[ticker, "Weight"] + excess / len(not_capped)

        df = cap_weights(df, stock_cap, tolerance)

    return df
