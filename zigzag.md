Viewed swing.py:1-105

Here is a complete, line-by-line breakdown of the algorithm used in `engine/swing.py` to extract "pin" data (structural trading sets) from tickers. 

The process is divided into 4 main phases: **Data Fetching**, **Local Extreme Detection**, **Deviation Filtering (ZigZag)**, and **Structure Pairing & Dynamic Sensitivity**.

---

### Phase 1: Data Fetching (`get_bybit_data`)
Before we can calculate swings, we need the raw price action data.
```python
def get_bybit_data(symbol, interval="60"):
    # 1. Fetch the last 1000 candles for the given timeframe (default 1-hour).
    response = session.get_kline(category="linear", symbol=symbol.upper(), interval=interval, limit=1000)
    data = response.get('result', {}).get('list', [])
    
    # 2. Put the data into a Pandas DataFrame for easy manipulation.
    df = pd.DataFrame(data, columns=['ts', 'open', 'high', 'low', 'close', 'vol', 'turnover'])
    
    # 3. Bybit returns data with the newest candle first (index 0). 
    # [::-1] reverses the dataframe so the oldest candle is first (chronological order).
    df = df[::-1].reset_index(drop=True)
    
    # 4. Ensure price columns are treated as numbers (floats) rather than strings.
    for col in ['high', 'low', 'close']: df[col] = pd.to_numeric(df[col])
    return df
```

### Phase 2: Local Extreme Detection (`calculate_zigzag` - Part 1)
The algorithm starts identifying structures by finding every "local" peak and valley in the chart.
```python
def calculate_zigzag(df, deviation_pct, pivot_legs=10):
    # 1. Rolling Window for Highs
    # It creates a 21-candle window (10 candles before + the current candle + 10 candles after).
    # If the current candle's 'high' is the absolute maximum value in this 21-candle window, 
    # it is flagged as `is_high` = True.
    if 'is_high' not in df.columns:
        df['is_high'] = (df['high'] == df['high'].rolling(window=pivot_legs*2+1, center=True).max())
        
    # 2. Rolling Window for Lows
    # Same logic for lows: if the current candle's 'low' is the absolute minimum in the 
    # 21-candle window, it is flagged as `is_low` = True.
    if 'is_low' not in df.columns:
        df['is_low'] = (df['low'] == df['low'].rolling(window=pivot_legs*2+1, center=True).min())
```

### Phase 3: Deviation Filtering / ZigZag Logic (`calculate_zigzag` - Part 2)
Not every local extreme is a structural pivot. The algorithm filters out "noise" by demanding the price moves by a minimum percentage (`deviation_pct`) to confirm a swing.
```python
    pivots = []
    last_val, last_type = None, None
    
    # Iterate chronologically through every candle in our data
    for i in range(len(df)):
        
        # IF WE FOUND A LOCAL HIGH:
        if df.iloc[i]['is_high']:
            val = df.iloc[i]['high']
            
            # Scenario A: We are currently looking for a High (last pivot was a Low or None)
            if last_type != 'high':
                # Does this high represent a sufficient percentage move UP from the last low?
                if last_val is None or val >= last_val * (1 + deviation_pct/100):
                    pivots.append({'type': 'High', 'price': val})
                    last_val, last_type = val, 'high' # We are now looking for a Low
                    
            # Scenario B: We already found a High, but haven't found a Low yet
            elif val > last_val:
                # This new high is higher than our previous high, so we overwrite the old one.
                # (The swing pushed higher before reversing)
                pivots[-1] = {'type': 'High', 'price': val}
                last_val = val

        # IF WE FOUND A LOCAL LOW: (Exact opposite logic)
        elif df.iloc[i]['is_low']:
            val = df.iloc[i]['low']
            ts = df.iloc[i]['ts']
            
            # Scenario A: We are looking for a Low (last pivot was a High)
            if last_type != 'low':
                # Does this low represent a sufficient percentage move DOWN from the last high?
                if last_val is None or val <= last_val * (1 - deviation_pct/100):
                    pivots.append({'type': 'Low', 'price': val, 'ts': ts})
                    last_val, last_type = val, 'low' # We are now looking for a High
                    
            # Scenario B: We already found a Low, but haven't found a High yet
            elif val < last_val:
                # This new low is lower than our previous low, so we overwrite the old one.
                pivots[-1] = {'type': 'Low', 'price': val, 'ts': ts}
                last_val = val
                
    return pivots # Returns an alternating sequence: [High, Low, High, Low...]
```

### Phase 4: Structure Pairing & Dynamic Sensitivity (`get_swing_sets`)
The entry-point function orchestrates the above pieces. Because some tickers move fast and some move slow, the algorithm uses a dynamic fallback mechanism to guarantee it always finds structures.

```python
def get_swing_sets(symbol, current_dev=5.0, num_sets=5, interval=None):
    # (Interval/Settings loading omitted for brevity - it just fetches the timeframe)
    
    df = get_bybit_data(symbol, interval=interval)
    if df is None: return []
        
    # 1. Define a sliding scale of sensitivity.
    # It starts strictly (e.g. 5.0% moves) and gets progressively looser (down to 0.1% moves)
    deviations_to_try = [current_dev]
    for d in [4.0, 3.0, 2.5, 2.0, 1.5, 1.0, 0.75, 0.5, 0.25, 0.1]:
        if d < current_dev:
            deviations_to_try.append(d)
            
    best_sets = []
    
    # 2. Try to find structures, looping from strict -> loose requirements
    for dev in deviations_to_try:
        pivots = calculate_zigzag(df, dev) 
        
        # 3. Pair the alternating Pivots into structural "Sets"
        paired_sets = []
        for i in range(len(pivots)):
            if pivots[i]['type'] == 'High':
                # Once we have a High, scan forward for the immediate next Low
                for j in range(i + 1, len(pivots)):
                    if pivots[j]['type'] == 'Low':
                        # Combine them into a single "pin" structure
                        paired_sets.append({'high': pivots[i]['price'], 'low': pivots[j]['price'], 'low_ts': pivots[j]['ts']})
                        break # Stop looking for lows; wait for the outer loop to find the next High
        
        # 4. Reverse the list so the most recent sets are at the top (index 0)
        locked_sets = paired_sets[::-1]
        
        # 5. Keep track of whichever deviation gave us the most sets
        if len(locked_sets) > len(best_sets):
            best_sets = locked_sets
            
        # 6. If we've found enough sets (default 5) to populate the bot's memory, 
        # stop looping immediately and return them.
        if len(best_sets) >= num_sets:
            return best_sets[:num_sets]
            
    # If we exhausted all deviations and couldn't find 5 sets, just return what we have.
    return best_sets[:num_sets]
```

### Summary of the Flow:
1. **Download 1000 candles**.
2. **Find all 21-candle peaks and valleys**.
3. **Filter peaks/valleys**: Demand a `5%` price swing to count as a "Pivot".
4. **Pair the Pivots**: High + immediate Low = 1 Set.
5. **Not enough Sets?**: Lower the requirement to `4%`. Repeat step 3. 
6. **Still not enough?**: Lower to `3%`, `2.5%`, etc., until we yield 5 solid, recent paired structures to return to the `pin` command.
