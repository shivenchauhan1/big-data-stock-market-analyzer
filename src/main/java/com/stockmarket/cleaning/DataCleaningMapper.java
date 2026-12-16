package com.stockmarket.cleaning;

import java.time.LocalDate;
import org.apache.hadoop.io.LongWritable;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Mapper;
import com.stockmarket.common.CleaningCounters;

public class DataCleaningMapper extends Mapper<LongWritable, Text, Text, Text> {

    private final Text outputKey = new Text();
    private final Text outputValue = new Text();

    @Override
    protected void map(LongWritable key, Text value, Context context) 
            throws java.io.IOException, InterruptedException {

        String line = value.toString().trim();

        if (line.isEmpty()) {
            context.getCounter(CleaningCounters.EMPTY_ROWS).increment(1);
            return;
        }

        String[] fields = line.split(",", -1);

        if (fields.length > 0 && fields[0].trim().equalsIgnoreCase("date")) {
            context.getCounter(CleaningCounters.HEADER_ROWS).increment(1);
            return;
        }

        if (fields.length != 7) {
            context.getCounter(CleaningCounters.MALFORMED_ROWS).increment(1);
            return;
        }

        try {
            String date = LocalDate.parse(fields[0].trim()).toString();
            double open = Double.parseDouble(fields[1].trim());
            double high = Double.parseDouble(fields[2].trim());
            double low = Double.parseDouble(fields[3].trim());
            double close = Double.parseDouble(fields[4].trim());
            long volume = Long.parseLong(fields[5].trim());
            String ticker = fields[6].trim().toUpperCase();

            if (!Double.isFinite(open) || !Double.isFinite(high)
                    || !Double.isFinite(low) || !Double.isFinite(close)
                    || open <= 0 || high <= 0 || low <= 0 || close <= 0
                    || volume < 0 || ticker.isEmpty()
                    || !ticker.matches("[A-Z0-9._-]+")
                    || high + 1e-9 < Math.max(open, Math.max(close, low))
                    || low - 1e-9 > Math.min(open, Math.min(close, high))) {

                context.getCounter(CleaningCounters.INVALID_ROWS).increment(1);
                return;
            }

            String[] cleanFields = {
                date,
                fields[1].trim(),
                fields[2].trim(),
                fields[3].trim(),
                fields[4].trim(),
                fields[5].trim(),
                ticker
            };

            outputKey.set(ticker + "\t" + date);
            outputValue.set(String.join(",", cleanFields));

            context.write(outputKey, outputValue);
            context.getCounter(CleaningCounters.VALID_ROWS).increment(1);

        } catch (NumberFormatException | java.time.format.DateTimeParseException e) {
            context.getCounter(CleaningCounters.INVALID_ROWS).increment(1);
        }
    }
}
