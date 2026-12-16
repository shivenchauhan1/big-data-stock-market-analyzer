# Big Data Stock Market Analyzer with Technical Indicators

A distributed stock market analysis system using Java MapReduce, Hadoop, HDFS and Apache Hive.

## Features
- Data cleaning and validation using Java MapReduce.
- Duplicate and invalid record handling.
- Stock-wise sorting by ticker and date.
- SMA 20 and SMA 50 calculation.
- EMA 12 and EMA 26 calculation.
- MACD, RSI 14 and daily returns.
- BULLISH, BEARISH, NEUTRAL and INSUFFICIENT_HISTORY signals.
- Hive SQL analytical queries.
- ORC storage, year-based partitioning and ticker-based bucketing.

## Dataset
Source: Kaggle S&P 500 Historical Stock Data
https://www.kaggle.com/datasets/camnugent/sandp500

File: all_stocks_5yr.csv

The dataset contains daily OHLCV stock records for 505 tickers.

Original records excluding header: 619040
Valid cleaned records: 619017
Invalid records removed: 23

The dataset is not included in this repository. Download it separately and place it inside the dataset directory.

## Technologies
- Java
- Apache Hadoop 3.4.2
- HDFS
- MapReduce
- Apache Hive 4.2.1
- Apache ORC
- Apache Maven

## Signal Rules
BULLISH: Close > SMA20 > SMA50 and RSI > 50.
BEARISH: Close < SMA20 < SMA50 and RSI < 50.
NEUTRAL: Neither condition is satisfied.
INSUFFICIENT_HISTORY: Not enough historical data.

These are historical rule-based classifications, not investment recommendations.

## Project Workflow
1. Upload stock data to HDFS.
2. Clean data using Java MapReduce.
3. Sort records by ticker and date.
4. Calculate technical indicators using Java MapReduce.
5. Store the output in HDFS.
6. Register output using Hive external tables.
7. Create ORC tables with year partitions.
8. Create a ticker-bucketed ORC table.
9. Execute analytical Hive queries.

## Build
Run: mvn clean package

## Data Cleaning Job
hadoop jar target/stock-market-analyzer-1.0.0.jar com.stockmarket.cleaning.DataCleaningDriver /user/shiven/stock_market/input/all_stocks_5yr.csv /user/shiven/stock_market/cleaned_v1

## Indicator Calculation Job
hadoop jar target/stock-market-analyzer-1.0.0.jar com.stockmarket.indicators.IndicatorDriver /user/shiven/stock_market/cleaned_v1 /user/shiven/stock_market/indicators_v2

## Project Structure
- src/: Java source code
- screenshots/: execution evidence
- hive/: Hive SQL scripts
- scripts/: utility scripts
- docs/: documentation
- dashboard/: visualization
- dataset/: local dataset, excluded from Git

## Processing Results
Cleaned records: 619017
Tickers processed: 505
Full indicator records: 594277
Warm-up records: 24740
Total indicator output: 619017

## Screenshots
The screenshots directory contains evidence of dataset verification, HDFS operations, MapReduce execution, technical indicators, Hive tables, ORC partitioning, bucketing and analytical queries.

## Project Status
Java MapReduce processing and the main Hive implementation have been executed successfully. Documentation and presentation work are in progress.
