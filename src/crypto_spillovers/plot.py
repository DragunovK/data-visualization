import panel as pn
import holoviews as hv
import pandas as pd
import numpy as np


hv.extension("bokeh")
pn.extension()


def plot_clusters(df_clustered, width=800, height=500):
    """
    Plot Monday stock returns grouped by KMeans weekend clusters
    """
    box_plot = hv.BoxWhisker(df_clustered, kdims=['cluster'], vdims=['Mon_Return'])    
    box_plot.opts(
        title="Monday Stock Returns by Weekend Crypto Regime",
        xlabel="Cluster",
        ylabel="Monday Stock Return",
        width=width,
        height=height,
        box_fill_color='#6dbfd8',
        tools=['hover'],
        toolbar='above'
    )    
    layout = pn.Column(
        box_plot
    )
    return layout

def plot_regression(btc_df, width=800, height=500, title=None):
    """
    Plot BTC Weekend Return vs Monday Stock Return with a regression line
    """
    scatter = hv.Scatter(btc_df, kdims=['Weekend_Return'], vdims=['Mon_Return'])
    clean_df = btc_df.dropna(subset=['Weekend_Return', 'Mon_Return'])
    if len(clean_df) > 1:
        slope, intercept = np.polyfit(clean_df['Weekend_Return'], clean_df['Mon_Return'], 1)
        trendline = hv.Slope(slope, intercept)
    else:        
        trendline = hv.Curve([])
    scatter.opts(
        color="#2779B4", 
        alpha=0.6, 
        size=6, 
        tools=['hover'],
        title=title or "BTC Weekend Return → Monday Stock Return"
    )
    trendline.opts(
        color='gray', 
        line_width=2, 
        line_dash='dashed'
    )
    plot = (scatter * trendline).opts(
        width=width,
        height=height,
        xlabel="Weekend Return (BTC)",
        ylabel="Monday Return (Stock)",
        toolbar='above'
    )
    layout = pn.Column(
        "## Regression Analysis",
        f"Scatter plot of Bitcoin Weekend Returns vs Monday Stock Returns (Slope: {slope:.4f})",
        plot
    )    
    return layout

def plot_heatmap(corr_df, width=1000, height=600):
    """
    Plot heatmap of pairwise crypto-stock correlations
    """
    heatmap = hv.HeatMap(corr_df, kdims=['Stock', 'Crypto'], vdims=['Correlation'])
    heatmap.opts(
        cmap='RdBu_r',       
        clim=(-1, 1),       
        colorbar=True,
        title="Weekend Crypto vs Monday Stock Return — Pairwise Correlation",
        xlabel="Stock Ticker",
        ylabel="Crypto Ticker",
        width=width,
        height=height,
        tools=['hover'],
        xrotation=45,
        toolbar='above'
    )    
    return heatmap


def create_candlesticks(asset_df: pd.DataFrame, prefix: str) -> hv.Overlay:
    asset_df["OpenCloseDelta"] = np.sign(asset_df["Close"] - asset_df["Open"])

    # to make candlesticks thicker
    asset_df["DateLeft"] = asset_df.index - pd.Timedelta(hours=12)
    asset_df["DateRight"] = asset_df.index + pd.Timedelta(hours=12)

    xlims = (asset_df.index.min(), asset_df.index.max())
    ylims = (asset_df["Low"].min(), asset_df["High"].max())

    asset_df = asset_df.rename(columns={
        "High": f"{prefix}High", 
        "Low": f"{prefix}Low", 
        "Open": f"{prefix}Open", 
        "Close": f"{prefix}Close"
    })

    sticks = hv.Rectangles(asset_df, kdims=["Date", f"{prefix}High", "Date", f"{prefix}Low"]).opts(
        ylabel=asset_df.loc[asset_df.index.min(), "Ticker"],
        xlim=xlims,
        ylim=ylims
    )
    candles = hv.Rectangles(asset_df, kdims=["DateLeft", f"{prefix}Open", "DateRight", f"{prefix}Close"], vdims=["OpenCloseDelta"])

    return sticks * candles


def interactive_price_viewer(stock_df, crypto_df, corr_df):
    heatmap = plot_heatmap(corr_df, width=650)

    pos_xy = hv.streams.Tap(source=heatmap, x="NVDA", y="TRX-USD")

    def select_assets_and_daterange(**kwargs):
        stock_ticker, crypto_ticker = kwargs["x"], kwargs["y"]
        date_slice = slice(*kwargs["value"])

        crypto = crypto_df[crypto_df["Ticker"] == crypto_ticker].loc[date_slice]
        stock = stock_df[stock_df["Ticker"] == stock_ticker].loc[date_slice]

        c = create_candlesticks(crypto, prefix="Crypto").opts(hv.opts.Rectangles(xaxis=None))
        s = create_candlesticks(stock, prefix="Stock")

        h1 = hv.VLines(
            crypto[(crypto["weekday"] == 5) | (crypto["weekday"] == 6)].index, 
            kdims="Date", 
            label="OffDay").opts(alpha=0.2, color="purple")
        h2 = hv.VLines(
            crypto[(crypto["weekday"] == 0)].index, 
            kdims="Date", 
            label="Monday").opts(alpha=0.2, color="red")

        layout = (c * h1 * h2 + s * h1 * h2).cols(1).opts(
            hv.opts.Rectangles(color="OpenCloseDelta", cmap="RdYlGn", symmetric=True, framewise=True, width=700, height=325),
            hv.opts.Layout(axiswise=True, framewise=True, shared_axes=True, merge_tools=True)
        )

        return layout

    date_range_slider = pn.widgets.DateRangeSlider(
        name="Date Range", 
        start=crypto_df.index.min(), 
        end=crypto_df.index.max(), 
        value=(crypto_df.index.max() - pd.Timedelta(days=45), crypto_df.index.max()), 
        width=650)
    
    dynamic_curves = hv.DynamicMap(select_assets_and_daterange, streams=[date_range_slider, pos_xy])

    return pn.Row(pn.Column(date_range_slider, heatmap), dynamic_curves)
