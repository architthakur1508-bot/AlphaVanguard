import time
import pandas as pd
import numpy as np
import yfinance as yf

def calculate_metrics(df, look_back=20, sma_short=20, sma_long=50, bb_multiplier=2.0):
    if len(df) < max(sma_long, 50):
        return None
        
    df['SMA_Short'] = df['Close'].rolling(window=sma_short).mean()
    df['SMA_Long'] = df['Close'].rolling(window=sma_long).mean()
    
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    df['RSI'] = 100 - (100 / (1 + (gain / loss.replace(0, np.nan))))
    df['RSI'] = df['RSI'].fillna(50)
    
    df['EMA_12'] = df['Close'].ewm(span=12, adjust=False).mean()
    df['EMA_26'] = df['Close'].ewm(span=26, adjust=False).mean()
    df['MACD'] = df['EMA_12'] - df['EMA_26']
    df['Signal_Line'] = df['MACD'].ewm(span=9, adjust=False).mean()
    
    df['BB_SMA'] = df['Close'].rolling(window=20).mean()
    df['BB_STD'] = df['Close'].rolling(window=20).std()
    df['Upper_Band'] = df['BB_SMA'] + (df['BB_STD'] * bb_multiplier)
    df['Lower_Band'] = df['BB_SMA'] - (df['BB_STD'] * bb_multiplier)
    
    df.dropna(subset=['SMA_Long', 'RSI', 'BB_STD'], inplace=True)
    if df.empty:
        return None
        
    signals = np.zeros(len(df))
    signals += np.where(df['SMA_Short'] > df['SMA_Long'], 1, 0)
    signals += np.where(df['RSI'] < 30, 1, np.where(df['RSI'] < 70, 0.5, 0))
    signals += np.where(df['MACD'] > df['Signal_Line'], 1, 0)
    signals += np.where(df['Close'] < df['Lower_Band'], 1, np.where(df['Close'] <= df['Upper_Band'], 0.5, 0))
    df['Probability'] = (signals / 4.0) * 100
    
    df['Future_Close'] = df['Close'].shift(-look_back)
    df['Profitable'] = np.where(df['Future_Close'] > df['Close'], 1, 0)
    
    backtest_zone = df.dropna(subset=['Future_Close'])
    strong_buys = backtest_zone[backtest_zone['Probability'] >= 75]
    
    total_signals = len(strong_buys)
    successful_conversions = strong_buys['Profitable'].sum()
    win_rate = (successful_conversions / total_signals * 100) if total_signals > 0 else 50.0
    
    return {
        "current_price": float(df['Close'].iloc[-1]),
        "probability": float(df['Probability'].iloc[-1]),
        "win_rate": float(win_rate),
        "total_signals": int(total_signals),
        "rsi": float(df['RSI'].iloc[-1])
    }

def build_nse_cache():
    print("Fetching active NSE Equities list...")
    try:
        url = "https://archives.nseindia.com/content/equities/EQUITY_LIS.csv"
        nse_data = pd.read_csv(url)
        tickers = [str(sym) + ".NS" for sym in nse_data['SYMBOL'].tolist()]
        print(f"Found {len(tickers)} active NSE stocks.")
    except Exception:
        print("Failed to reach NSE website. Using fallback list.")
        fallback_symbols = ["RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK", "SBIN", "BHARTIARTL", "ITC"]
        tickers = [sym + ".NS" for sym in fallback_symbols]
        
    processed_results = []
    batch_size = 30 # Downloads 30 stocks at a time to prevent IP bans
    
    for i in range(0, len(tickers), batch_size):
        batch = tickers[i:i+batch_size]
        print(f"Processing batch {i//batch_size + 1}...")
        
        for ticker in batch:
            try:
                stock_obj = yf.Ticker(ticker)
                hist = stock_obj.history(period="5y")
                
                if hist.empty or len(hist) < 100:
                    continue
                    
                metrics = calculate_metrics(hist)
                if metrics is not None:
                    processed_results.append({
                        "Ticker": ticker,
                        "Price": metrics["current_price"],
                        "Confidence": metrics["probability"],
                        "WinRate": metrics["win_rate"],
                        "TotalSignals": metrics["total_signals"],
                        "RSI": metrics["rsi"]
                    })
            except Exception:
                continue
                
        # Pause for 3 seconds between batches to mimic human behavior
        time.sleep(3)
        
    if processed_results:
        output_df = pd.DataFrame(processed_results)
        output_df.to_csv("nse_scan_results.csv", index=False)
        print("\nSUCCESS! Database updated: nse_scan_results.csv has been created.")

if __name__ == "__main__":
    build_nse_cache()
