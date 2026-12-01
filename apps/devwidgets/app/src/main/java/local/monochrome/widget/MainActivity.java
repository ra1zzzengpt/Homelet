package local.monochrome.widget;

import android.app.Activity;
import android.appwidget.AppWidgetManager;
import android.content.ComponentName;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.provider.Settings;
import android.view.View;
import android.view.WindowInsets;
import android.widget.Button;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

public class MainActivity extends Activity {
    private final Handler handler = new Handler();
    private View preview, miniPreview, modePreview;
    private TextView modeStatus;
    private Button access;
    private final Runnable tick = new Runnable() {
        public void run() { render(); handler.postDelayed(this, 1000); }
    };
    private int dp(int n) { return Math.round(n * getResources().getDisplayMetrics().density); }
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        AppSettings.read(this);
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
        text(root, "DevWidgets", 28, "#E0E0E0");
        text(root, "Your activity. Your focus.", 15, "#A0A0A0");
        button(root, "GitHub and server settings", v -> startActivity(new Intent(this, SettingsActivity.class)));
        text(root, "GitHub + Server · 4 × 2", 18, "#E0E0E0");
        preview = getLayoutInflater().inflate(R.layout.widget, root, false);
        root.addView(preview, new LinearLayout.LayoutParams(-1, dp(156)));
        preview.findViewById(R.id.refresh).setOnClickListener(v -> refresh());
        View.OnClickListener profile = v -> {
            String name = AppSettings.read(this).user.username;
            startActivity(name.isEmpty() ? new Intent(this, SettingsActivity.class) : new Intent(Intent.ACTION_VIEW, android.net.Uri.parse("https://github.com/" + name)));
        };
        preview.findViewById(R.id.github_link).setOnClickListener(profile);
        preview.findViewById(R.id.contributions).setOnClickListener(profile);
        button(root, "Add GitHub + Server", v -> pin(StatusWidget.class));

        text(root, "Contributions · 2 × 1", 18, "#E0E0E0");
        miniPreview = getLayoutInflater().inflate(R.layout.calendar_widget, root, false);
        root.addView(miniPreview, new LinearLayout.LayoutParams(dp(164), dp(82)));
        miniPreview.findViewById(R.id.mini_graph).setOnClickListener(v -> refresh());
        button(root, "Add Contributions", v -> pin(CalendarWidget.class));
        text(root, "Only the squares: 13 weeks of your GitHub activity. Tap to refresh. Brighter means more contributions; outlines mean no data. A dimmed grid is cached after a failed update.", 14, "#A0A0A0");

        text(root, "Dev / Life · 2 × 1", 18, "#E0E0E0");
        modePreview = getLayoutInflater().inflate(R.layout.modes_widget, root, false);
        root.addView(modePreview, new LinearLayout.LayoutParams(dp(164), dp(82)));
        modePreview.findViewById(R.id.dev_button).setOnClickListener(v -> mode(true));
        modePreview.findViewById(R.id.life_button).setOnClickListener(v -> mode(false));
        button(root, "Add Dev / Life", v -> pin(ModeWidget.class));
        modeStatus = text(root, "", 14, "#E0E0E0");
        access = button(root, "Allow Do Not Disturb access", v -> {
            try { startActivity(new Intent(Settings.ACTION_NOTIFICATION_POLICY_ACCESS_SETTINGS)); }
            catch (RuntimeException e) { Toast.makeText(this, "Open Android Settings and allow Do Not Disturb access for DevWidgets.", Toast.LENGTH_LONG).show(); }
        });
        button(root, "Open Android Modes", v -> {
            try { startActivity(new Intent("android.settings.ZEN_MODE_SETTINGS")); }
            catch (RuntimeException e) { startActivity(new Intent(Settings.ACTION_SETTINGS)); }
        });
        text(root, "Dev hides notification interruptions and mutes ringing, vibration, media, alarms and system sounds. Allow Do Not Disturb access once, then tap Dev again. Alarms are also silenced while Dev is active.", 14, "#A0A0A0");
        text(root, "Life turns off DevWidgets' mode and restores sound levels. Previously silent streams use a modest 25% level. Other Android modes may still block notifications; Life will open their settings if needed. DND bypass exceptions, emergency alerts, ongoing-call audio and protected system behavior cannot be fully controlled by an app.", 14, "#A0A0A0");
        text(root, "GitHub calendars refresh about every 30 minutes; Android may delay updates to save battery. Manual refresh has a 15-second cooldown. Server checks only open a TCP connection to your configured endpoint, without logging in. An open port does not guarantee service health. No ads or analytics.", 13, "#A0A0A0");
    }
    private void pin(Class<?> provider) {
        AppWidgetManager manager = AppWidgetManager.getInstance(this);
        if (manager.isRequestPinAppWidgetSupported()) manager.requestPinAppWidget(new ComponentName(this, provider), null, null);
        else Toast.makeText(this, "Long-press the home screen → Widgets → DevWidgets", Toast.LENGTH_LONG).show();
    }
    private void mode(boolean dev) { startActivity(new Intent(this, ModeActionActivity.class).setAction(dev ? "DEV" : "LIFE")); }
    private Button button(LinearLayout root, String title, View.OnClickListener action) {
        Button b = new Button(this); b.setText(title); b.setOnClickListener(action); root.addView(b); return b;
    }
    private TextView text(LinearLayout root, String value, int size, String color) {
        TextView v = new TextView(this); v.setText(value); v.setTextSize(size); v.setTextColor(Color.parseColor(color));
        v.setPadding(0, dp(10), 0, dp(8)); root.addView(v); return v;
    }
    private void refresh() { RefreshJob.request(this); Toast.makeText(this, "Refresh requested", Toast.LENGTH_SHORT).show(); }
    private void render() {
        if (preview == null) return;
        UserConfig config = AppSettings.read(this).user;
        SharedPreferences p = StatusWidget.prefs(this);
        ((TextView)preview.findViewById(R.id.github_link)).setText(config.username.isEmpty() ? "Set up GitHub" : config.username);
        ((TextView)preview.findViewById(R.id.server_address)).setText(config.endpoint());
        ((ImageView)preview.findViewById(R.id.contributions)).setImageBitmap(ContributionGraph.bitmap(p.getString("calendar", "")));
        ((TextView)preview.findViewById(R.id.github_time)).setText(StatusWidget.githubTime(p));
        ((TextView)preview.findViewById(R.id.server)).setText(config.host.isEmpty() ? "Set up" : StatusWidget.server(p));
        ((TextView)preview.findViewById(R.id.server_time)).setText(StatusWidget.serverTime(p));
        ((ImageView)miniPreview.findViewById(R.id.mini_graph)).setImageBitmap(ContributionGraph.mini(p.getString("calendar", ""), !p.getString("github_error", "").isEmpty()));
        modeStatus.setText(ModeController.status(this));
        access.setText(ModeController.hasAccess(this) ? "Manage Do Not Disturb access" : "Allow Do Not Disturb access");
        modePreview.findViewById(R.id.dev_button).setBackgroundResource(ModeController.devActive(this) ? R.drawable.mode_active : R.drawable.mode_idle);
        modePreview.findViewById(R.id.life_button).setBackgroundResource(ModeController.lifeActive(this) ? R.drawable.mode_active : R.drawable.mode_idle);
    }
    @Override public void onStart() { super.onStart(); handler.post(tick); RefreshJob.request(this); ModeWidget.render(this); }
    @Override public void onStop() { handler.removeCallbacks(tick); super.onStop(); }
}
