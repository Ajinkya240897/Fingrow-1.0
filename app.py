# Minimal patched Fingrow fetcher app (v1.1 patch)
import streamlit as st
st.set_page_config(page_title='Fingrow Patch', layout='wide')
st.title('Fingrow Patch v1.1')
import pandas as pd, numpy as np, requests, io, time
import yfinance as yf
from datetime import datetime, timedelta

ticker = st.text_input('Ticker', 'CDSL')
fmp = st.text_input('FMP API Key (optional)', type='password')
run = st.button('Run')
if not run:
    st.stop()

def http_get(url, timeout=10):
    headers = {'User-Agent':'Mozilla/5.0'}
    try:
        return requests.get(url, timeout=timeout, headers=headers)
    except Exception as e:
        return None

def try_yahoo_csv(sym):
    p1 = int(time.mktime(datetime(2000,1,1).timetuple()))
    p2 = int(time.mktime((datetime.now()+timedelta(days=1)).timetuple()))
    url = f'https://query1.finance.yahoo.com/v7/finance/download/{sym}?period1={p1}&period2={p2}&interval=1d&events=history&includeAdjustedClose=true'
    r = http_get(url)
    if r and r.status_code==200 and 'Date' in r.text:
        try:
            df = pd.read_csv(io.StringIO(r.text), parse_dates=['Date']).set_index('Date')
            if 'Close' in df.columns and len(df)>=30:
                return df[['Open','High','Low','Close','Volume']].dropna()
        except:
            return None
    return None

# Try yfinance
candidates = [ticker, ticker+'.NS', ticker+'.BO']
for sym in candidates:
    try:
        df = yf.download(sym, period='8y', interval='1d', progress=False, threads=False)
        if isinstance(df, pd.DataFrame) and 'Close' in df.columns and len(df)>=30:
            st.success(f'Fetched {len(df)} rows via yf.download for {sym}')
            st.dataframe(df.tail())
            raise SystemExit
    except Exception as e:
        st.write('yf.download error for', sym, str(e))

# Try Yahoo CSV
for sym in candidates:
    parsed = try_yahoo_csv(sym)
    if parsed is not None:
        st.success(f'Fetched {len(parsed)} rows via Yahoo CSV for {sym}')
        st.dataframe(parsed.tail())
        raise SystemExit

# Try FMP fallback
if fmp:
    try:
        s = ticker.split('.')[0]
        url = f'https://financialmodelingprep.com/api/v3/historical-price-full/{s}.NS?apikey={fmp}'
        r = http_get(url)
        if r and r.status_code==200:
            j = r.json()
            if 'historical' in j and j['historical']:
                df = pd.DataFrame(j['historical'])
                df['date'] = pd.to_datetime(df['date'])
                df = df.set_index('date').sort_index()
                df = df.rename(columns={'open':'Open','high':'High','low':'Low','close':'Close','volume':'Volume'})
                if len(df)>=30:
                    st.success(f'Fetched {len(df)} rows via FMP for {s}.NS')
                    st.dataframe(df.tail())
                    raise SystemExit
    except Exception as e:
        st.write('FMP fetch error', str(e))

st.error('All fetch methods failed. Please check ticker spelling, network, or provide FMP API key.')
