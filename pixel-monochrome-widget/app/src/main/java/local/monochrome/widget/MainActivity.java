package local.monochrome.widget;

import android.app.Activity;
import android.appwidget.AppWidgetManager;
import android.content.ComponentName;
import android.graphics.Color;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.view.View;
import android.view.WindowInsets;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

public class MainActivity extends Activity {
    private final Handler handler = new Handler();
    private View preview;
    private final Runnable tick = new Runnable() {
        public void run() { render(); handler.postDelayed(this, 1000); }
    };
    private int dp(int n) { return Math.round(n * getResources().getDisplayMetrics().density); }
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        ScrollView scroll = new ScrollView(this);
        final LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL); root.setPadding(dp(20), dp(24), dp(20), dp(24));
        root.setBackgroundColor(Color.rgb(18,18,18)); scroll.addView(root); setContentView(scroll);
        if (Build.VERSION.SDK_INT >= 30) {
            getWindow().setDecorFitsSystemWindows(false);
            root.setOnApplyWindowInsetsListener(new View.OnApplyWindowInsetsListener() {
                public WindowInsets onApplyWindowInsets(View v, WindowInsets insets) {
                    android.graphics.Insets bars = insets.getInsets(WindowInsets.Type.systemBars());
                    root.setPadding(dp(20)+bars.left, dp(24)+bars.top, dp(20)+bars.right, dp(24)+bars.bottom);
                    return insets;
                }
            });
        }
        text(root, "Monochrome Status", 28, "#E0E0E0");
        text(root, "GitHub activity + TCP availability", 15, "#A0A0A0");
        preview = getLayoutInflater().inflate(R.layout.widget, root, false);
        LinearLayout.LayoutParams card = new LinearLayout.LayoutParams(-1, dp(156)); card.topMargin = dp(24); card.bottomMargin = dp(20);
        root.addView(preview, card);
        preview.findViewById(R.id.refresh).setOnClickListener(new View.OnClickListener() { public void onClick(View v) { refresh(); }});
        View.OnClickListener profile = new View.OnClickListener() { public void onClick(View v) {
            startActivity(new android.content.Intent(android.content.Intent.ACTION_VIEW, android.net.Uri.parse("https://github.com/ra1zzzengpt")));
        }};
        preview.findViewById(R.id.github_link).setOnClickListener(profile);
        preview.findViewById(R.id.contributions).setOnClickListener(profile);
        Button add = new Button(this); add.setText("Add 4 × 2 widget"); root.addView(add);
        add.setOnClickListener(new View.OnClickListener() { public void onClick(View v) {
            AppWidgetManager manager = AppWidgetManager.getInstance(MainActivity.this);
            if (manager.isRequestPinAppWidgetSupported()) {
                manager.requestPinAppWidget(new ComponentName(MainActivity.this, StatusWidget.class), null, null);
            } else Toast.makeText(MainActivity.this, "Long-press the home screen → Widgets → Monochrome Status", Toast.LENGTH_LONG).show();
        }});
        Button update = new Button(this); update.setText("Refresh now"); root.addView(update);
        update.setOnClickListener(new View.OnClickListener() { public void onClick(View v) { refresh(); }});
        text(root, "GitHub: ra1zzzengpt\nServer: 109.230.160.49:2222", 16, "#E0E0E0");
        text(root, "Checks whether a TCP connection can be opened. A reachable port does not guarantee a healthy service. No password or server login is required.", 14, "#A0A0A0");
        text(root, "Compact 4 × 2 layout. GH and TCP show separate update times. Background refresh runs about every 30 minutes; Android may delay it to save battery. Tap ↻ to refresh, with at least 15 seconds between requests.", 14, "#A0A0A0");
        text(root, "One square per day over 26 weeks. Lighter squares mean more GitHub contributions, including commits and pull requests. An outline means data is unavailable for that day. If a refresh fails, the last calendar remains visible with a cached label. Connections go only to GitHub and your server. No ads or analytics.", 14, "#A0A0A0");
    }
    private void text(LinearLayout root, String value, int size, String color) {
        TextView v = new TextView(this); v.setText(value); v.setTextSize(size); v.setTextColor(Color.parseColor(color));
        v.setPadding(0, dp(10), 0, dp(8)); root.addView(v);
    }
    private void refresh() { RefreshJob.request(this); Toast.makeText(this, "Refresh requested", Toast.LENGTH_SHORT).show(); }
    private void render() {
        if (preview == null) return;
        android.content.SharedPreferences p = StatusWidget.prefs(this);
        ((android.widget.ImageView)preview.findViewById(R.id.contributions)).setImageBitmap(ContributionGraph.bitmap(p.getString("calendar", "")));
        ((TextView)preview.findViewById(R.id.github_time)).setText(StatusWidget.githubTime(p));
        ((TextView)preview.findViewById(R.id.server)).setText(StatusWidget.server(p));
        ((TextView)preview.findViewById(R.id.server_time)).setText(StatusWidget.serverTime(p));
    }
    @Override public void onStart() { super.onStart(); handler.post(tick); RefreshJob.request(this); }
    @Override public void onStop() { handler.removeCallbacks(tick); super.onStop(); }
}
