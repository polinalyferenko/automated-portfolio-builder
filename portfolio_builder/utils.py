"""Helpers with no network dependency."""
import pandas as pd


def to_naive_dates(series):
    """Drop time zones so series with different calendars can be aligned by calendar date."""
    series = series.copy()
    series.index = pd.to_datetime(series.index.date)
    return series
