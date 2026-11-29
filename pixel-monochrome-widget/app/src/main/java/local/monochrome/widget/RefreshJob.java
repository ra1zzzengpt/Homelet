package local.monochrome.widget;

import android.app.job.JobInfo;
import android.app.job.JobParameters;
import android.app.job.JobScheduler;
import android.app.job.JobService;
import android.content.ComponentName;
import android.content.Context;
import android.content.SharedPreferences;
import android.net.ConnectivityManager;
import android.os.SystemClock;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.net.URL;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicBoolean;


public class RefreshJob extends JobService {
    private static final int PERIODIC = 1101, MANUAL = 1102;
    private static final AtomicBoolean RUNNING = new AtomicBoolean(false);
    private static final ExecutorService IO = Executors.newSingleThreadExecutor();
    private volatile boolean stopped;
    static void schedule(Context c) {
        JobScheduler j = c.getSystemService(JobScheduler.class);
        j.schedule(new JobInfo.Builder(PERIODIC, new ComponentName(c, RefreshJob.class))
            .setPeriodic(30 * 60 * 1000L).setPersisted(true).build());
    }
    static void request(Context c) {
        long now = System.currentTimeMillis();
        SharedPreferences p = StatusWidget.prefs(c);
        if (RUNNING.get() || now - p.getLong("requested_at", 0) < 15000) return;
        int result = c.getSystemService(JobScheduler.class).schedule(new JobInfo.Builder(MANUAL,
            new ComponentName(c, RefreshJob.class)).setOverrideDeadline(0).build());
        if (result == JobScheduler.RESULT_SUCCESS) p.edit().putLong("requested_at", now).apply();
    }
    static void cancel(Context c) {
        JobScheduler j = c.getSystemService(JobScheduler.class); j.cancel(PERIODIC); j.cancel(MANUAL);
    }
    @Override public boolean onStartJob(final JobParameters params) {
        if (!RUNNING.compareAndSet(false, true)) return false;
        stopped = false;
        IO.execute(new Runnable() { public void run() {
            try { refresh(); }
            finally {
                RUNNING.set(false);
                if (!stopped) { StatusWidget.render(RefreshJob.this); jobFinished(params, false); }
            }
        }});
        return true;
    }
    @Override public boolean onStopJob(JobParameters p) { stopped = true; return true; }
    private void refresh() {
        SharedPreferences p = StatusWidget.prefs(this);
        ConnectivityManager cm = getSystemService(ConnectivityManager.class);
        if (cm == null || cm.getActiveNetwork() == null) {
            p.edit().putString("server_state", "offline").putLong("server_at", System.currentTimeMillis())
                .putString("github_error", "No network").apply(); return;
        }
        String state = "failed"; long latency = 0;
        try (Socket socket = new Socket()) {
            long start = SystemClock.elapsedRealtime();
            socket.connect(new InetSocketAddress("109.230.160.49", 2222), 4000);
            latency = SystemClock.elapsedRealtime() - start; state = "up";
        } catch (Exception ignored) { /* Failure is a failed connection, not proof the host is down. */ }
        if (stopped) return;
        p.edit().putString("server_state", state).putLong("latency", latency)
            .putLong("server_at", System.currentTimeMillis()).apply();
        StatusWidget.render(this);
        // Public profile calendar: no token. Keep the cached graph on errors.
        if (System.currentTimeMillis() < p.getLong("calendar_retry_at", 0)) return;
        HttpURLConnection c = null;
        try {
            c = (HttpURLConnection) new URL("https://github.com/users/ra1zzzengpt/contributions").openConnection();
            c.setConnectTimeout(5000); c.setReadTimeout(5000);
            c.setRequestProperty("User-Agent", "MonochromeStatus/1.2");
            c.setRequestProperty("Accept", "text/html");
            if (p.contains("calendar_etag")) c.setRequestProperty("If-None-Match", p.getString("calendar_etag", ""));
            int status = c.getResponseCode();
            if (status == 304) {
                if (!p.contains("calendar")) throw new java.io.IOException("Missing cached calendar");
                if (!stopped) p.edit().putLong("calendar_at", System.currentTimeMillis()).putString("github_error", "").apply();
                return;
            }
            if (status != 200) {
                if (status == 403 || status == 429) {
                    long retry = System.currentTimeMillis() + 30 * 60 * 1000L;
                    try { retry = Math.max(retry, System.currentTimeMillis() + Math.min(86400L, Long.parseLong(c.getHeaderField("Retry-After"))) * 1000L); } catch (Exception ignored) {}
                    p.edit().putLong("calendar_retry_at", retry).apply();
                }
                throw new java.io.IOException("GitHub HTTP " + status);
            }
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            try (InputStream in = c.getInputStream()) {
                byte[] b = new byte[4096]; int n;
                while ((n = in.read(b)) != -1) {
                    if (out.size() + n > 2097152) throw new java.io.IOException("GitHub response too large");
                    out.write(b, 0, n);
                }
            }
            String calendar = Contributions.encode(Contributions.parse(out.toString("UTF-8")));
            if (!stopped) {
                SharedPreferences.Editor e = p.edit().putString("calendar", calendar)
                    .putLong("calendar_at", System.currentTimeMillis()).putString("github_error", "").remove("calendar_retry_at");
                String etag = c.getHeaderField("ETag"); if (etag != null) e.putString("calendar_etag", etag); else e.remove("calendar_etag");
                e.apply();
            }
        } catch (Exception e) {
            if (!stopped) p.edit().putString("github_error", e.getMessage() != null && e.getMessage().startsWith("GitHub HTTP") ? e.getMessage() : "GitHub unavailable").apply();
        } finally { if (c != null) c.disconnect(); }
    }
}
