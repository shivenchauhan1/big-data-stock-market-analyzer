-- Big Data Stock Market Analyzer
-- Hive database, external tables, ORC partitioning and bucketing

CREATE DATABASE IF NOT EXISTS stock_market_analyzer;
USE stock_market_analyzer;

-- 1. External table for cleaned MapReduce output

CREATE EXTERNAL TABLE IF NOT EXISTS stock_cleaned_text (
    trade_date STRING,
    open_price DOUBLE,
    high_price DOUBLE,
    low_price DOUBLE,
    close_price DOUBLE,
    volume BIGINT,
    ticker STRING
)
ROW FORMAT DELIMITED
FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION '/user/shiven/stock_market/cleaned_v1';

-- 2. External table for technical indicator MapReduce output

CREATE EXTERNAL TABLE IF NOT EXISTS stock_indicators_text (
    trade_date STRING,
    ticker STRING,
    open_price DOUBLE,
    high_price DOUBLE,
    low_price DOUBLE,
    close_price DOUBLE,
    volume BIGINT,
    sma20 DOUBLE,
    sma50 DOUBLE,
    ema12 DOUBLE,
    ema26 DOUBLE,
    macd DOUBLE,
    rsi14 DOUBLE,
    daily_return DOUBLE,
    signal STRING
)
ROW FORMAT DELIMITED
FIELDS TERMINATED BY '\t'
STORED AS TEXTFILE
LOCATION '/user/shiven/stock_market/indicators_v2';

-- 3. Enable dynamic partitioning

SET hive.exec.dynamic.partition=true;
SET hive.exec.dynamic.partition.mode=nonstrict;

-- 4. Create year-partitioned ORC table

CREATE TABLE IF NOT EXISTS stock_orc_partitioned (
    trade_date STRING,
    open_price DOUBLE,
    high_price DOUBLE,
    low_price DOUBLE,
    close_price DOUBLE,
    volume BIGINT,
    ticker STRING
)
PARTITIONED BY (trade_year INT)
STORED AS ORC;

-- 5. Load cleaned data into the partitioned ORC table

INSERT OVERWRITE TABLE stock_orc_partitioned
PARTITION (trade_year)
SELECT
    trade_date,
    open_price,
    high_price,
    low_price,
    close_price,
    volume,
    ticker,
    CAST(SUBSTR(trade_date, 1, 4) AS INT) AS trade_year
FROM stock_cleaned_text;

-- 6. Enable bucketing and create an 8-bucket ORC table

SET hive.enforce.bucketing=true;

CREATE TABLE IF NOT EXISTS stock_orc_bucketed (
    trade_date STRING,
    open_price DOUBLE,
    high_price DOUBLE,
    low_price DOUBLE,
    close_price DOUBLE,
    volume BIGINT,
    ticker STRING
)
CLUSTERED BY (ticker)
INTO 8 BUCKETS
STORED AS ORC;

-- 7. Load data into the bucketed ORC table

INSERT OVERWRITE TABLE stock_orc_bucketed
SELECT
    trade_date,
    open_price,
    high_price,
    low_price,
    close_price,
    volume,
    ticker
FROM stock_orc_partitioned;
