package com.stockmarket.indicators;

import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Partitioner;

public class StockPartitioner
        extends Partitioner<StockCompositeKey, Text> {

    @Override
    public int getPartition(
            StockCompositeKey key,
            Text value,
            int numPartitions) {

        return Math.floorMod(
                key.getTicker().hashCode(),
                numPartitions
        );
    }
}
