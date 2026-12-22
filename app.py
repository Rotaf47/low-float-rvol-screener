
import streamlit as st
import yfinance as yf
import pandas as pd
import time

st.set_page_config(
    page_title="Low Float RVOL Screener",
    layout="wide"
)

st.title("🚀 Low Float Stock RVOL Screener")

st.markdown(
    "Scan tickers for low float and relative volume. "
    "Results are ranked by RVOL descending."
)

# -------------------------
# INPUTS
# -------------------------

tickers_input = st.text_area(
    "Enter tickers separated by commas",
    value="VBIO, SIF, AIMD, IGC, XCUR, APRE, JSPR, ATOS",
    height=120
)

max_float = st.number_input(
    "Maximum Float (shares)",
    min_value=100000,
    max_value=1000000000,
    value=10000000,
    step=1000000
)

scan_button = st.button("SCAN STOCKS", type="primary")

# -------------------------
# SCANNER
# -------------------------

def scan_stocks(tickers, max_float):

    results = []

    progress = st.progress(0)
    status = st.empty()

    for i, ticker in enumerate(tickers):

        status.text(f"Scanning {ticker}...")

        try:
            stock = yf.Ticker(ticker)

            info = stock.info

            float_shares = info.get("floatShares")
            shares_outstanding = info.get("sharesOutstanding")
            current_price = info.get("currentPrice")

            hist = stock.history(period="1mo")

            if hist.empty:
                raise Exception("No price history")

            current_volume = hist["Volume"].iloc[-1]

            avg_volume = hist["Volume"].tail(20).mean()

            rvol = (
                current_volume / avg_volume
                if avg_volume > 0
                else None
            )

            results.append({
                "Ticker": ticker,
                "Price": current_price,
                "Float": float_shares,
                "Shares Outstanding": shares_outstanding,
                "Latest Volume": current_volume,
                "20D Avg Volume": avg_volume,
                "RVOL": rvol,
                "Low Float": (
                    float_shares is not None
                    and float_shares <= max_float
                )
            })

        except Exception as e:

            results.append({
                "Ticker": ticker,
                "Price": None,
                "Float": None,
                "Shares Outstanding": None,
                "Latest Volume": None,
                "20D Avg Volume": None,
                "RVOL": None,
                "Low Float": False
            })

        progress.progress((i + 1) / len(tickers))

        time.sleep(0.1)

    status.text("Scan complete!")

    df = pd.DataFrame(results)

    # RVOL DESCENDING
    df = df.sort_values(
        by="RVOL",
        ascending=False,
        na_position="last"
    )

    return df


# -------------------------
# RESULTS
# -------------------------

if scan_button:

    tickers = [
        t.strip().upper()
        for t in tickers_input.split(",")
        if t.strip()
    ]

    tickers = list(dict.fromkeys(tickers))

    if not tickers:

        st.warning("Please enter tickers.")

    else:

        df = scan_stocks(tickers, max_float)

        st.subheader("All Stocks Ranked by RVOL")

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

        # LOW FLOAT ONLY
        low_float_df = df[df["Low Float"] == True]

        st.subheader("Low Float Stocks Ranked by RVOL")

        st.dataframe(
            low_float_df,
            use_container_width=True,
            hide_index=True
        )

        st.metric(
            "Total Tickers",
            len(df)
        )

        st.metric(
            "Low Float Matches",
            len(low_float_df)
        )

        # CSV DOWNLOAD
        csv = df.to_csv(index=False).encode("utf-8")

        st.download_button(
            label="Download Results CSV",
            data=csv,
            file_name="low_float_rvol_screener.csv",
            mime="text/csv"
        )