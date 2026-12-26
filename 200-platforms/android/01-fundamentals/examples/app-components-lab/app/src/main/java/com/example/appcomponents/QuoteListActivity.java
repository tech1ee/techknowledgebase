package com.example.appcomponents;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.widget.Button;

public final class QuoteListActivity extends Activity {
    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        Button open = new Button(this);
        open.setText("Open quote Q-1042");
        open.setOnClickListener(view -> {
            Intent intent = new Intent(this, QuoteDetailActivity.class);
            intent.putExtra(QuoteDetailActivity.EXTRA_QUOTE_ID, "Q-1042");
            startActivity(intent);
        });
        setContentView(open);
    }
}
