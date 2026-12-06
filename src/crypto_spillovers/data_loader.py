import pandas as pd
import yfinance as yf
import datetime as dt
from pathlib import Path

"""
Downloads price data for stocks and crypto from Yahoo Finance
from 01/01/2025 ~ 11/30/2025. Handles multiple tickers, cleans the data.
"""
def download_market_data(tickers, start, end, interval="1d", filename=None):
    """
    Download price data for multiple tickers and combine them into one dataframe.
    
    Args:
        tickers: List of ticker symbols like ["AAPL", "MSFT", "BTC-USD", "ETH-USD"]
        start: Start date as string "YYYY-MM-DD"
        end: End date as string "YYYY-MM-DD"  
        interval: Data frequency - "1h", "1d", "1wk", etc. Default is "1d"
        filename: Where to save the CSV. Deault is None
        prefix: Label to add before ticker name, like "EQUITY" or "CRYPTO"
    
    Returns:
        DataFrame with all the price data
    """
    
    # Downloading the data
    data = yf.download(
        tickers,
        start=start,
        end=end,
        interval=interval,
        group_by="ticker",
        auto_adjust=True,
        threads=True
    )
    
    dataframes = []
    
    for ticker in tickers:
        try:
            # Get data for this ticker and remove empty rows
            ticker_data = data[ticker].dropna(how="all")
            
            if ticker_data.empty:
                print("Not found")
                continue
                
            # Make a copy
            df = ticker_data.copy()
            
            # Add ticker and reorder columns
            df["Ticker"] = ticker
            df = df[["Ticker"] + [c for c in df.columns if c != "Ticker"]]
            
            dataframes.append(df)
            
        except Exception as e:
            print("Failed to process")
            continue
    
    # Make sure we got at least some data
    if not dataframes:
        raise ValueError("Couldn't download any data !!")
    
    # Combine all dataframes
    result = pd.concat(dataframes)
    result.index.name = "Date"
    
    # Save to CSV if requested
    if filename:
        try:
            result.to_feather(filename)
            print(f"File saved: {filename}")
        except Exception as e:
            print(f"File not saved: {e}")
    
    return result


if __name__ == "__main__":
    
    # Date range for the data
    start_date = "2025-01-01"
    end_date = "2025-12-02"
    
    # S&P 500 Companies by Market Cap
    # https://www.slickcharts.com/sp500
    stock_tickers = [
        "NVDA", "AAPL", "MSFT", "AMZN", "GOOGL", 
        "AVGO", "META", "TSLA", "BRK-B", "JPM",
        "LLY", "WMT", "ORCL", "V", "MA", 
        "XOM", "NFLX", "JNJ", "PLTR", "COST"]
    
    # Top 20 Cryptos by Volume
    crypto_tickers = [
        'BTC-USD', 'ETH-USD', 'XRP-USD', 'SOL-USD', 'DOGE-USD', 
        'BNB-USD','PEPE24478-USD', 'ADA-USD', 'BCH-USD', 'DAI-USD', 
        'SUI20947-USD', 'LTC-USD', 'TRX-USD', 'SHIB-USD', 'AVAX-USD', 
        'LINK-USD', 'ETC-USD', 'FIL-USD', 'XLM-USD', 'HYPE32196-USD']
    
    # Download stock data
    print("\n=== Downloading Stock Data ===")
    stocks = download_market_data(
        stock_tickers, 
        start_date, 
        end_date, 
        interval="1d",
        filename="stocks_all.arrow"
    )
    
    # Download crypto data
    print("\n=== Downloading Crypto Data ===")
    crypto = download_market_data(
        crypto_tickers, 
        start_date, 
        end_date, 
        interval="1d",
        filename="cryptos_all.arrow"
    )