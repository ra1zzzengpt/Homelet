package local.monochrome.widget;

import android.app.AutomaticZenRule;
import android.app.NotificationManager;
import android.content.ComponentName;
import android.content.Context;
import android.content.SharedPreferences;
import android.media.AudioManager;
import android.net.Uri;
import android.os.Build;
import android.service.notification.Condition;
import android.service.notification.ZenPolicy;
import java.util.Map;

/** Only owns the DevWidgets rule; never disables other apps' or system modes. */
final class ModeController {
    private static final Uri CONDITION = Uri.parse("condition://local.monochrome.widget/dev");
    private static final int[] STREAMS = {AudioManager.STREAM_MUSIC, AudioManager.STREAM_ALARM,
        AudioManager.STREAM_SYSTEM, AudioManager.STREAM_RING, AudioManager.STREAM_NOTIFICATION};

    static SharedPreferences prefs(Context c) { return c.getSharedPreferences("sound_modes", Context.MODE_PRIVATE); }
    static boolean hasAccess(Context c) {
        NotificationManager n = c.getSystemService(NotificationManager.class);
        return n != null && n.isNotificationPolicyAccessGranted();
    }
    private static String ruleId(Context c, NotificationManager n) {
        String id = prefs(c).getString("rule_id", "");
        if (!id.isEmpty() && n.getAutomaticZenRule(id) != null) return id;
        // Recover if a process was killed between rule creation and saving its ID.
        for (Map.Entry<String, AutomaticZenRule> entry : n.getAutomaticZenRules().entrySet()) {
            if (CONDITION.equals(entry.getValue().getConditionId())) {
                prefs(c).edit().putString("rule_id", entry.getKey()).commit();
                return entry.getKey();
            }
        }
        return null;
    }
    private static void setRule(Context c, boolean enabled) {
        NotificationManager n = c.getSystemService(NotificationManager.class);
        if (Build.VERSION.SDK_INT < 29) {
            n.setInterruptionFilter(enabled ? NotificationManager.INTERRUPTION_FILTER_NONE : NotificationManager.INTERRUPTION_FILTER_ALL);
            return;
        }
        String id = ruleId(c, n);
        if (!enabled && id == null) return;
        if (enabled) {
            ZenPolicy policy = new ZenPolicy.Builder().disallowAllSounds().hideAllVisualEffects().build();
            if (id == null) {
                AutomaticZenRule rule = new AutomaticZenRule("DevWidgets · Dev", null,
                    new ComponentName(c.getPackageName(), c.getPackageName() + ".ModeSettings"), CONDITION,
                    policy, NotificationManager.INTERRUPTION_FILTER_PRIORITY, true);
                id = n.addAutomaticZenRule(rule);
                if (id == null) throw new IllegalStateException("Android could not create Dev mode");
                prefs(c).edit().putString("rule_id", id).commit();
            } else {
                AutomaticZenRule rule = n.getAutomaticZenRule(id);
                rule.setEnabled(true);
                rule.setZenPolicy(policy);
                rule.setInterruptionFilter(NotificationManager.INTERRUPTION_FILTER_PRIORITY);
                if (!n.updateAutomaticZenRule(id, rule)) throw new IllegalStateException("Android could not update Dev mode");
            }
        }
        n.setAutomaticZenRuleState(id, new Condition(CONDITION, enabled ? "Dev" : "Life",
            enabled ? Condition.STATE_TRUE : Condition.STATE_FALSE));
    }

    static synchronized void apply(final Context c, boolean dev) {
        final AudioManager audio = c.getSystemService(AudioManager.class);
        final SharedPreferences p = prefs(c);
        SoundSession.apply(new SoundSession.Device() {
            public boolean allowed() { return hasAccess(c); }
            public int[] volumes() {
                int[] result = new int[STREAMS.length];
                for (int i=0; i<STREAMS.length; i++) result[i] = audio.getStreamVolume(STREAMS[i]);
                return result;
            }
            public int[] maximums() {
                int[] result = new int[STREAMS.length];
                for (int i=0; i<STREAMS.length; i++) result[i] = audio.getStreamMaxVolume(STREAMS[i]);
                return result;
            }
            public int[] saved() {
                if (!p.getBoolean("snapshot", false)) return null;
                int[] result = new int[STREAMS.length];
                for (int i=0; i<STREAMS.length; i++) result[i] = p.getInt("volume_" + STREAMS[i], -1);
                return result;
            }
            public void save(int[] levels) {
                SharedPreferences.Editor e = p.edit().putBoolean("snapshot", true);
                for (int i=0; i<STREAMS.length; i++) e.putInt("volume_" + STREAMS[i], levels[i]);
                if (!e.commit()) throw new IllegalStateException("Could not save sound levels");
            }
            public void rule(boolean active) {
                setRule(c, active);
                p.edit().putBoolean("dev_requested", active).commit();
            }
            public void silentRinger(boolean silent) {
                audio.setRingerMode(silent ? AudioManager.RINGER_MODE_SILENT : AudioManager.RINGER_MODE_NORMAL);
            }
            public void volume(int index, int value) { audio.setStreamVolume(STREAMS[index], value, 0); }
            public void clear() {
                SharedPreferences.Editor e = p.edit().putBoolean("snapshot", false);
                for (int stream : STREAMS) e.remove("volume_" + stream);
                if (!e.commit()) throw new IllegalStateException("Could not finish restoring sound");
            }
        }, dev);
    }

    static boolean devActive(Context c) {
        if (!hasAccess(c)) return false;
        try {
            NotificationManager n = c.getSystemService(NotificationManager.class);
            if (Build.VERSION.SDK_INT >= 29) {
                String id = ruleId(c, n);
                if (id == null || !n.getAutomaticZenRule(id).isEnabled()) return false;
                if (Build.VERSION.SDK_INT >= 35) return n.getAutomaticZenRuleState(id) == Condition.STATE_TRUE;
            }
            return prefs(c).getBoolean("dev_requested", false) && n.getCurrentInterruptionFilter() != NotificationManager.INTERRUPTION_FILTER_ALL;
        } catch (RuntimeException e) { return false; }
    }
    static boolean lifeActive(Context c) {
        return hasAccess(c) && c.getSystemService(NotificationManager.class).getCurrentInterruptionFilter() == NotificationManager.INTERRUPTION_FILTER_ALL
            && c.getSystemService(AudioManager.class).getRingerMode() == AudioManager.RINGER_MODE_NORMAL;
    }
    static String status(Context c) {
        if (!hasAccess(c)) return "Setup required: allow Do Not Disturb access.";
        if (devActive(c)) return "Dev mode is active. Notifications and sound are silenced.";
        if (lifeActive(c)) return "Life mode: notifications and sound are enabled.";
        return "Another mode or silent setting is active. Life cannot disable other Android modes.";
    }
}
