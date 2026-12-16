-- Big Data Stock Market Analyzer
-- Analytical queries using Hive

USE stock_market_analyzer;

-- 1. Count cleaned stock records

SELECT COUNT(*) AS total_cleaned_records
FROM stock_cleaned_text;

-- 2. Count records stored in ORC

SELECT COUNT(*) AS total_orc_records
FROM stock_orc_partitioned;

-- 3. Show year-wise stock record distribution

SELECT
    trade_year,
    COUNT(*) AS total_records
FROM stock_orc_partitioned
GROUP BY trade_year
ORDER BY trade_year;

-- 4. Filter records using the year partition

SELECT ticker, trade_date, close_price
FROM stock_orc_partitioned
WHERE trade_year = 2017
LIMIT 10;

-- 5. Verify bucketed table records

SELECT COUNT(*) AS total_bucketed_records
FROM stock_orc_bucketed;

-- 6. Top 10 stocks by average closing price

SELECT
    ticker,
    ROUND(AVG(close_price), 2) AS avg_closing_price
FROM stock_orc_bucketed
GROUP BY ticker
ORDER BY avg_closing_price DESC
LIMIT 10;

-- 7. Technical indicator signal distribution

SELECT
    signal,
    COUNT(*) AS total_records
FROM stock_indicators_text
GROUP BY signal
ORDER BY total_records DESC;

-- 8. Latest bullish stocks, ordered by RSI

SELECT ticker, trade_date, close_price, sma20, sma50, rsi14, macd, signal
FROM (
    SELECT
        ticker, trade_date, close_price, sma20, sma50, rsi14, macd, signal,
        ROW_NUMBER() OVER (
            PARTITION BY ticker
            ORDER BY trade_date DESC
        ) AS rn
    FROM stock_indicators_text
) latest
WHERE rn = 1 AND signal = 'BULLISH'
ORDER BY rsi14 DESC
LIMIT 10;

-- 9. Latest bearish stocks, ordered by RSI

SELECT ticker, trade_date, close_price, sma20, sma50, rsi14, macd, signal
FROM (
    SELECT
        ticker, trade_date, close_price, sma20, sma50, rsi14, macd, signal,
        ROW_NUMBER() OVER (
            PARTITION BY ticker
            ORDER BY trade_date DESC
        ) AS rn
    FROM stock_indicators_text
) latest
WHERE rn = 1 AND signal = 'BEARISH'
ORDER BY rsi14 ASC
LIMIT 10;

-- 10. Latest daily gainers

SELECT ticker, trade_date, close_price, daily_return, rsi14, macd, signal
FROM (
    SELECT
        ticker, trade_date, close_price, daily_return, rsi14, macd, signal,
        ROW_NUMBER() OVER (
            PARTITION BY ticker
            ORDER BY trade_date DESC
        ) AS rn
    FROM stock_indicators_text
) latest
WHERE rn = 1 AND daily_return IS NOT NULL
ORDER BY daily_return DESC
LIMIT 10;

-- 11. Latest daily losers

SELECT ticker, trade_date, close_price, daily_return, rsi14, macd, signal
FROM (
    SELECT
        ticker, trade_date, close_price, daily_return, rsi14, macd, signal,
        ROW_NUMBER() OVER (
            PARTITION BY ticker
            ORDER BY trade_date DESC
        ) AS rn
    FROM stock_indicators_text
) latest
WHERE rn = 1 AND daily_return IS NOT NULL
ORDER BY daily_return ASC
LIMIT 10;

-- 12. Final validation of indicator records

SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT ticker) AS total_tickers,
    MIN(trade_date) AS first_trading_date,
    MAX(trade_date) AS latest_trading_date
FROM stock_indicators_text;
