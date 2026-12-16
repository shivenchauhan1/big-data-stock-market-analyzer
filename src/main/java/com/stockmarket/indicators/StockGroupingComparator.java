package com.stockmarket.indicators;

import org.apache.hadoop.io.WritableComparable;
import org.apache.hadoop.io.WritableComparator;

public class StockGroupingComparator extends WritableComparator {

    public StockGroupingComparator() {
        super(StockCompositeKey.class, true);
    }

    @Override
    public int compare(WritableComparable a, WritableComparable b) {

        StockCompositeKey key1 = (StockCompositeKey) a;
        StockCompositeKey key2 = (StockCompositeKey) b;

        return key1.getTicker().compareTo(key2.getTicker());
    }
}
