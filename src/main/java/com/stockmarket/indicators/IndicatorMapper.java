package com.stockmarket.indicators;

import java.io.IOException;
import java.time.LocalDate;
import java.time.format.DateTimeParseException;
import java.util.Locale;

import org.apache.hadoop.io.LongWritable;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Mapper;

import com.stockmarket.common.IndicatorCounters;

public class IndicatorMapper
        extends Mapper<LongWritable, Text, StockCompositeKey, Text> {

    private final StockCompositeKey outputKey = new StockCompositeKey();
    private final Text outputValue = new Text();

    @Override
    protected void map(
            LongWritable key,
            Text value,
            Context context) throws IOException, InterruptedException {

        String line = value.toString().trim();

        if (line.isEmpty()) {
            return;
        }

        String[] fields = line.split(",", -1);

        if (fields.length > 0 &&
                fields[0].trim().equalsIgnoreCase("date")) {
            context.getCounter(IndicatorCounters.HEADER_ROWS).increment(1);
            return;
        }

        if (fields.length != 7) {
            context.getCounter(IndicatorCounters.MALFORMED_ROWS).increment(1);
            return;
        }

        try {
            String date = LocalDate.parse(fields[0].trim()).toString();

            double open = Double.parseDouble(fields[1].trim());
            double high = Double.parseDouble(fields[2].trim());
            double low = Double.parseDouble(fields[3].trim());
            double close = Double.parseDouble(fields[4].trim());

            long volume = Long.parseLong(fields[5].trim());

            String ticker = fields[6].trim().toUpperCase(Locale.ROOT);

            if (!Double.isFinite(open) || !Double.isFinite(high)
                    || !Double.isFinite(low) || !Double.isFinite(close)
                    || open <= 0 || high <= 0 || low <= 0 || close <= 0
                    || volume < 0 || ticker.isEmpty()
                    || !ticker.matches("[A-Z0-9._-]+")
                    || high + 1e-9 < Math.max(open, Math.max(close, low))
                    || low - 1e-9 > Math.min(open, Math.min(close, high))) {

                context.getCounter(IndicatorCounters.INVALID_ROWS).increment(1);
                return;
            }

            outputKey.set(ticker, date);

            String cleanRecord = String.join(",",
                    date,
                    fields[1].trim(),
                    fields[2].trim(),
                    fields[3].trim(),
                    fields[4].trim(),
                    fields[5].trim(),
                    ticker
            );

            outputValue.set(cleanRecord);

            context.write(outputKey, outputValue);

            context.getCounter(IndicatorCounters.MAP_VALID_ROWS).increment(1);

        } catch (NumberFormatException | DateTimeParseException e) {
            context.getCounter(IndicatorCounters.INVALID_ROWS).increment(1);
        }
    }
}
