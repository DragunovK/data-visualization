from pathlib import Path
import pandas as pd
import numpy as np


def load_data(stock_path, crypto_path):
    """Load stock & crypto price datasets."""
    stock_df = pd.read_feather(stock_path)
    crypto_df = pd.read_feather(crypto_path)

    return stock_df, crypto_df


def clean_and_compute_returns(stock_df, crypto_df):
    """Clean data, compute log returns, add weekday/week columns."""

    # Convert volume type
    stock_df["Volume"] = stock_df["Volume"].astype(float)
    crypto_df["Volume"] = crypto_df["Volume"].astype(float)

    # Index must be datetime
    if not isinstance(stock_df.index, pd.DatetimeIndex):
        stock_df = stock_df.set_index("Date")

    if not isinstance(crypto_df.index, pd.DatetimeIndex):
        crypto_df = crypto_df.set_index("Date")

    # Create weekday columns
    stock_df["weekday"] = stock_df.index.weekday
    crypto_df["weekday"] = crypto_df.index.weekday

    # Daily log returns per ticker
    stock_df["Return"] = (
        stock_df.groupby("Ticker")["Close"]
        .transform(lambda x: np.log(x / x.shift(1)))
    )
    crypto_df["Return"] = (
        crypto_df.groupby("Ticker")["Close"]
        .transform(lambda x: np.log(x / x.shift(1)))
    )

    # Drop NaN returns
    stock_df = stock_df.dropna(subset=["Return"])
    crypto_df = crypto_df.dropna(subset=["Return"])

    # Week column
    stock_df["Week"] = stock_df.index.to_period("W")
    crypto_df["Week"] = crypto_df.index.to_period("W")

    return stock_df, crypto_df


def compute_weekly_merged(stock_df, crypto_df):
    """Compute Weekend crypto return + Monday stock return and merge them."""

    # Weekend crypto (Sat=5, Sun=6)
    crypto_weekend = (
        crypto_df[crypto_df.index.dayofweek >= 5]
        .groupby(["Ticker", "Week"])["Return"]
        .sum()
        .reset_index()
        .rename(columns={"Return": "Weekend_Return"})
    )

    # Monday stock return (weekday=0)
    stock_monday = (
        stock_df[stock_df.index.dayofweek == 0]
        .copy()
        .reset_index()
    )

    stock_monday["Week"] = stock_monday["Date"].dt.to_period("W")
    stock_monday = (
        stock_monday[["Ticker", "Week", "Return"]]
        .rename(columns={"Return": "Mon_Return"})
    )

    # Merge Monday stock returns with weekend crypto returns
    merged = stock_monday.merge(
        crypto_weekend, on="Week", how="inner", suffixes=("_stock", "_crypto")
    )

    return merged


def final_dataset(stock_path, crypto_path):
    stock_df, crypto_df = load_data(stock_path, crypto_path)
    stock_df, crypto_df = clean_and_compute_returns(stock_df, crypto_df)
    merged = compute_weekly_merged(stock_df, crypto_df)
    return merged