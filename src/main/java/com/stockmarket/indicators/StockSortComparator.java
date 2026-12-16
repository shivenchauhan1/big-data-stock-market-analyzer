package com.stockmarket.indicators;

import org.apache.hadoop.io.WritableComparable;
import org.apache.hadoop.io.WritableComparator;

public class StockSortComparator extends WritableComparator {

    public StockSortComparator() {
        super(StockCompositeKey.class, true);
    }

    @Override
    public int compare(WritableComparable a, WritableComparable b) {
        return ((StockCompositeKey) a).compareTo(
                (StockCompositeKey) b
        );
    }
}
