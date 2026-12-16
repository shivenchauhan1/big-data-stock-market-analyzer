package com.stockmarket.indicators;

import java.io.DataInput;
import java.io.DataOutput;
import java.io.IOException;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.io.WritableComparable;

public class StockCompositeKey implements WritableComparable<StockCompositeKey> {

    private Text ticker = new Text();
    private Text date = new Text();

    public StockCompositeKey() {
    }

    public void set(String ticker, String date) {
        this.ticker.set(ticker);
        this.date.set(date);
    }

    public Text getTicker() {
        return ticker;
    }

    public Text getDate() {
        return date;
    }

    @Override
    public void write(DataOutput out) throws IOException {
        ticker.write(out);
        date.write(out);
    }

    @Override
    public void readFields(DataInput in) throws IOException {
        ticker.readFields(in);
        date.readFields(in);
    }

    @Override
    public int compareTo(StockCompositeKey other) {
        int result = ticker.compareTo(other.ticker);
        if (result != 0) {
            return result;
        }
        return date.compareTo(other.date);
    }

    @Override
    public int hashCode() {
        return 31 * ticker.hashCode() + date.hashCode();
    }

    @Override
    public boolean equals(Object obj) {
        if (!(obj instanceof StockCompositeKey)) {
            return false;
        }

        StockCompositeKey other = (StockCompositeKey) obj;

        return ticker.equals(other.ticker)
                && date.equals(other.date);
    }
}
