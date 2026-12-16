package com.stockmarket.cleaning;

import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.fs.FileSystem;
import org.apache.hadoop.fs.Path;
import org.apache.hadoop.io.NullWritable;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Job;
import org.apache.hadoop.mapreduce.lib.input.FileInputFormat;
import org.apache.hadoop.mapreduce.lib.output.FileOutputFormat;
import org.apache.hadoop.mapreduce.lib.input.TextInputFormat;
import org.apache.hadoop.mapreduce.lib.output.TextOutputFormat;

import com.stockmarket.common.CleaningCounters;

public class DataCleaningDriver {

    public static void main(String[] args) throws Exception {

        if (args.length != 2) {
            System.err.println(
                "Usage: DataCleaningDriver <input_path> <output_path>"
            );
            System.exit(2);
        }

        Configuration conf = new Configuration();

        conf.setLong(
            "mapreduce.input.fileinputformat.split.maxsize",
            8L * 1024 * 1024
        );

        Job job = Job.getInstance(conf, "Stock Market Data Cleaning");

        job.setJarByClass(DataCleaningDriver.class);

        job.setMapperClass(DataCleaningMapper.class);
        job.setReducerClass(DataCleaningReducer.class);

        job.setMapOutputKeyClass(Text.class);
        job.setMapOutputValueClass(Text.class);

        job.setOutputKeyClass(NullWritable.class);
        job.setOutputValueClass(Text.class);

        job.setInputFormatClass(TextInputFormat.class);
        job.setOutputFormatClass(TextOutputFormat.class);

        job.setNumReduceTasks(2);

        Path inputPath = new Path(args[0]);
        Path outputPath = new Path(args[1]);

        FileSystem fs = outputPath.getFileSystem(conf);

        if (fs.exists(outputPath)) {
            System.err.println("Output path already exists: " + outputPath);
            System.err.println("Choose a new output path.");
            System.exit(2);
        }

        FileInputFormat.addInputPath(job, inputPath);
        FileOutputFormat.setOutputPath(job, outputPath);

        boolean success = job.waitForCompletion(true);

        System.out.println("\n===== STOCK DATA CLEANING RESULTS =====");

        for (CleaningCounters counter : CleaningCounters.values()) {
            System.out.println(
                counter.name() + " = " +
                job.getCounters().findCounter(counter).getValue()
            );
        }

        System.exit(success ? 0 : 1);
    }
}
