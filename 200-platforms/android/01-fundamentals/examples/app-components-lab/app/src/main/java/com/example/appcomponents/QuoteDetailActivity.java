package com.example.appcomponents;

import android.app.Activity;
import android.os.Bundle;
import android.widget.TextView;

public final class QuoteDetailActivity extends Activity {
    static final String EXTRA_QUOTE_ID = "com.example.appcomponents.QUOTE_ID";

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        String quoteId = getIntent().getStringExtra(EXTRA_QUOTE_ID);
        TextView detail = new TextView(this);
        detail.setText(quoteId == null ? "Missing quote ID" : "Quote " + quoteId);
        setContentView(detail);
    }
}
