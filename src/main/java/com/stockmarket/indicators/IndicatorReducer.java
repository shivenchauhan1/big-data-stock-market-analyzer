package com.stockmarket.indicators;

import java.io.IOException;
import java.util.ArrayDeque;
import java.util.Deque;
import java.util.Locale;

import org.apache.hadoop.io.NullWritable;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Reducer;

import com.stockmarket.common.IndicatorCounters;

public class IndicatorReducer
        extends Reducer<StockCompositeKey, Text, NullWritable, Text> {

    private static final int RSI_PERIOD = 14;
    private static final double EMA12_ALPHA = 2.0 / 13.0;
    private static final double EMA26_ALPHA = 2.0 / 27.0;

    private static String format(Double value) {
        if (value == null) {
            return "NULL";
        }

        return String.format(Locale.US, "%.6f", value);
    }

    private static double calculateRsi(double avgGain, double avgLoss) {

        if (avgLoss == 0.0) {
            return avgGain == 0.0 ? 50.0 : 100.0;
        }

        double rs = avgGain / avgLoss;

        return 100.0 - (100.0 / (1.0 + rs));
    }

    @Override
    protected void reduce(
            StockCompositeKey key,
            Iterable<Text> values,
            Context context) throws IOException, InterruptedException {

        Deque<Double> window20 = new ArrayDeque<>();
        Deque<Double> window50 = new ArrayDeque<>();

        double sum20 = 0.0;
        double sum50 = 0.0;

        int ema12Count = 0;
        int ema26Count = 0;

        double ema12Seed = 0.0;
        double ema26Seed = 0.0;

        Double ema12 = null;
        Double ema26 = null;

        int rsiChanges = 0;
        double initialGain = 0.0;
        double initialLoss = 0.0;

        double averageGain = 0.0;
        double averageLoss = 0.0;

        Double previousClose = null;

        long rowsWritten = 0;

        for (Text value : values) {

            String record = value.toString();
            String[] fields = record.split(",", -1);

            if (fields.length != 7) {
                context.getCounter(IndicatorCounters.INVALID_ROWS).increment(1);
                continue;
            }

            double close;

            try {
                close = Double.parseDouble(fields[4].trim());
            } catch (NumberFormatException e) {
                context.getCounter(IndicatorCounters.INVALID_ROWS).increment(1);
                continue;
            }

            if (!Double.isFinite(close) || close <= 0) {
                context.getCounter(IndicatorCounters.INVALID_ROWS).increment(1);
                continue;
            }

            Double dailyReturn = null;

            if (previousClose != null) {
                dailyReturn = ((close - previousClose) / previousClose) * 100.0;
            }

            Double rsi = null;

            if (previousClose != null) {

                double change = close - previousClose;
                double gain = Math.max(change, 0.0);
                double loss = Math.max(-change, 0.0);

                if (rsiChanges < RSI_PERIOD) {

                    initialGain += gain;
                    initialLoss += loss;
                    rsiChanges++;

                    if (rsiChanges == RSI_PERIOD) {
                        averageGain = initialGain / RSI_PERIOD;
                        averageLoss = initialLoss / RSI_PERIOD;
                        rsi = calculateRsi(averageGain, averageLoss);
                    }

                } else {

                    averageGain =
                            (averageGain * (RSI_PERIOD - 1) + gain)
                            / RSI_PERIOD;

                    averageLoss =
                            (averageLoss * (RSI_PERIOD - 1) + loss)
                            / RSI_PERIOD;

                    rsi = calculateRsi(averageGain, averageLoss);
                }
            }

            previousClose = close;

            window20.addLast(close);
            sum20 += close;

            if (window20.size() > 20) {
                sum20 -= window20.removeFirst();
            }

            Double sma20 = null;

            if (window20.size() == 20) {
                sma20 = sum20 / 20.0;
            }

            window50.addLast(close);
            sum50 += close;

            if (window50.size() > 50) {
                sum50 -= window50.removeFirst();
            }

            Double sma50 = null;

            if (window50.size() == 50) {
                sma50 = sum50 / 50.0;
            }

            ema12Count++;

            if (ema12Count <= 12) {

                ema12Seed += close;

                if (ema12Count == 12) {
                    ema12 = ema12Seed / 12.0;
                }

            } else {

                ema12 = EMA12_ALPHA * close
                        + (1.0 - EMA12_ALPHA) * ema12;
            }

            ema26Count++;

            if (ema26Count <= 26) {

                ema26Seed += close;

                if (ema26Count == 26) {
                    ema26 = ema26Seed / 26.0;
                }

            } else {

                ema26 = EMA26_ALPHA * close
                        + (1.0 - EMA26_ALPHA) * ema26;
            }

            Double macd = null;

            if (ema12 != null && ema26 != null) {
                macd = ema12 - ema26;
            }

            String signal = "INSUFFICIENT_HISTORY";

            if (sma20 != null && sma50 != null && rsi != null) {

                if (close > sma20 && sma20 > sma50 && rsi > 50.0) {
                    signal = "BULLISH";

                } else if (close < sma20
                        && sma20 < sma50 && rsi < 50.0) {
                    signal = "BEARISH";

                } else {
                    signal = "NEUTRAL";
                }
            }

            String output = String.join("\t",
                    fields[0],
                    fields[6],
                    fields[1],
                    fields[2],
                    fields[3],
                    fields[4],
                    fields[5],
                    format(sma20),
                    format(sma50),
                    format(ema12),
                    format(ema26),
                    format(macd),
                    format(rsi),
                    format(dailyReturn),
                    signal
            );

            context.write(NullWritable.get(), new Text(output));

            rowsWritten++;

            if ("INSUFFICIENT_HISTORY".equals(signal)) {
                context.getCounter(IndicatorCounters.WARMUP_ROWS).increment(1);
            } else {
                context.getCounter(IndicatorCounters.FULL_INDICATOR_ROWS).increment(1);
            }

            context.getCounter(IndicatorCounters.INDICATOR_ROWS_WRITTEN).increment(1);
        }

        if (rowsWritten > 0) {
            context.getCounter(IndicatorCounters.TICKERS_PROCESSED).increment(1);
        }
    }
}
