package local.monochrome.widget;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.Uri;
import android.widget.RemoteViews;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;

public class StatusWidget extends AppWidgetProvider {
    static final String REFRESH = "local.monochrome.widget.REFRESH";
    static SharedPreferences prefs(Context c) { return c.getSharedPreferences("snapshot", Context.MODE_PRIVATE); }
    static String time(long t) { return t == 0 ? "—" : new SimpleDateFormat("dd MMM HH:mm", Locale.ENGLISH).format(new Date(t)); }
    static int[] ids(Context c) {
        return AppWidgetManager.getInstance(c).getAppWidgetIds(new ComponentName(c, StatusWidget.class));
    }
    static String githubTime(SharedPreferences p) {
        String err = p.getString("github_error", "");
        if (!p.contains("calendar")) return err.isEmpty() ? "GH · Not loaded" : "GH · Unavailable";
        return (err.isEmpty() ? "GH · " : "GH cached · ") + time(p.getLong("calendar_at", 0));
    }
    static String server(SharedPreferences p) {
        String s = p.getString("server_state", "unknown");
        if (s.equals("up")) return "Up · " + p.getLong("latency", 0) + " ms";
        if (s.equals("offline")) return "No network";
        if (s.equals("failed")) return "Unreachable";
        return "Not checked";
    }
    static String serverTime(SharedPreferences p) {
        long checked = p.getLong("server_at", 0);
        return checked == 0 ? "TCP · Not checked" : "TCP · " + time(checked);
    }

    static void render(Context c) {
        SharedPreferences p = prefs(c);
        RemoteViews v = new RemoteViews(c.getPackageName(), R.layout.widget);
        v.setImageViewBitmap(R.id.contributions, ContributionGraph.bitmap(p.getString("calendar", "")));
        v.setTextViewText(R.id.github_time, githubTime(p));
        v.setTextViewText(R.id.server, server(p));
        v.setTextViewText(R.id.server_time, serverTime(p));
        Intent refresh = new Intent(c, StatusWidget.class).setAction(REFRESH);
        v.setOnClickPendingIntent(R.id.refresh, PendingIntent.getBroadcast(c, 1, refresh, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE));
        Intent link = new Intent(Intent.ACTION_VIEW, Uri.parse("https://github.com/ra1zzzengpt"));
        PendingIntent profile = PendingIntent.getActivity(c, 2, link, PendingIntent.FLAG_IMMUTABLE);
        v.setOnClickPendingIntent(R.id.github_link, profile);
        v.setOnClickPendingIntent(R.id.contributions, profile);
        AppWidgetManager.getInstance(c).updateAppWidget(ids(c), v);
    }
    @Override public void onReceive(Context c, Intent i) {
        super.onReceive(c, i);
        if (REFRESH.equals(i.getAction())) RefreshJob.request(c);
    }
    @Override public void onUpdate(Context c, AppWidgetManager m, int[] ids) {
        render(c); RefreshJob.schedule(c); RefreshJob.request(c);
    }
    @Override public void onEnabled(Context c) { RefreshJob.schedule(c); }
    @Override public void onDisabled(Context c) { RefreshJob.cancel(c); }
}
