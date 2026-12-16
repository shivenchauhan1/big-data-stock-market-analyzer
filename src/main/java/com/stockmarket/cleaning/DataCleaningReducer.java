package com.stockmarket.cleaning;

import java.io.IOException;
import java.util.TreeSet;

import org.apache.hadoop.io.NullWritable;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Reducer;

import com.stockmarket.common.CleaningCounters;

public class DataCleaningReducer
        extends Reducer<Text, Text, NullWritable, Text> {

    @Override
    protected void reduce(Text key, Iterable<Text> values, Context context)
            throws IOException, InterruptedException {

        TreeSet<String> uniqueRecords = new TreeSet<>();
        long occurrences = 0;

        for (Text value : values) {
            uniqueRecords.add(value.toString());
            occurrences++;
        }

        if (uniqueRecords.size() == 1) {

            context.write(NullWritable.get(), new Text(uniqueRecords.first()));

            context.getCounter(CleaningCounters.CLEAN_RECORDS_WRITTEN)
                    .increment(1);

            if (occurrences > 1) {
                context.getCounter(CleaningCounters.EXACT_DUPLICATE_ROWS_REMOVED)
                        .increment(occurrences - 1);
            }

        } else if (uniqueRecords.size() > 1) {

            context.getCounter(CleaningCounters.CONFLICTING_DUPLICATE_KEYS)
                    .increment(1);

            context.getCounter(CleaningCounters.CONFLICTING_ROWS_REJECTED)
                    .increment(occurrences);
        }
    }
}
