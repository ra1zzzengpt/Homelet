package local.monochrome.widget;

import java.util.Arrays;

public class SoundSessionTest {
    static class Device implements SoundSession.Device {
        int[] current = {7, 6, 3, 4, 4}, max = {15, 7, 7, 7, 7}, snapshot;
        boolean permission = true, dev, silent, failSave, failRule;
        int failIndex = -1, saves, mutations;
        public boolean allowed() { return permission; }
        public int[] volumes() { return current.clone(); }
        public int[] maximums() { return max.clone(); }
        public int[] saved() { return snapshot == null ? null : snapshot.clone(); }
        public void save(int[] values) {
            if (failSave) throw new IllegalStateException("Storage unavailable");
            snapshot = values.clone(); saves++;
        }
        public void rule(boolean active) {
            if (failRule) throw new SecurityException("Permission revoked during switch");
            dev = active; mutations++;
        }
        public void silentRinger(boolean value) { silent = value; mutations++; }
        public void volume(int index, int value) {
            if (index == failIndex) throw new IllegalStateException("Volume unavailable");
            current[index] = value; mutations++;
        }
        public void clear() { snapshot = null; }
    }
    static void check(boolean value, String message) { if (!value) throw new AssertionError(message); }
    static void fails(Runnable action) {
        try { action.run(); } catch (RuntimeException expected) { return; }
        throw new AssertionError("Expected failure");
    }
    public static void main(String[] args) {
        Device d = new Device();
        int[] original = d.current.clone();
        SoundSession.apply(d, true);
        SoundSession.apply(d, true);
        check(d.saves == 1 && Arrays.equals(d.snapshot, original), "Repeated Dev lost original levels");
        check(d.dev && d.silent && Arrays.equals(d.current, new int[5]), "Dev did not mute");
        SoundSession.apply(d, false);
        check(!d.dev && !d.silent && d.snapshot == null && Arrays.equals(d.current, original), "Life failed to restore");
        SoundSession.apply(d, false);
        check(Arrays.equals(d.current, original), "Repeated Life changed sound levels");

        Device denied = new Device(); denied.permission = false;
        fails(() -> SoundSession.apply(denied, true));
        fails(() -> SoundSession.apply(denied, false));
        check(denied.mutations == 0 && denied.snapshot == null, "Denied access changed device");
        Device storage = new Device(); storage.failSave = true;
        fails(() -> SoundSession.apply(storage, true));
        check(storage.mutations == 0, "Muted before snapshot persisted");

        Device partial = new Device(); partial.failIndex = 2;
        fails(() -> SoundSession.apply(partial, true));
        check(Arrays.equals(partial.snapshot, original), "Partial mute lost snapshot");
        fails(() -> SoundSession.apply(partial, false));
        check(Arrays.equals(partial.snapshot, original), "Partial restore lost snapshot");
        partial.failIndex = -1;
        SoundSession.apply(partial, false);
        check(Arrays.equals(partial.current, original) && partial.snapshot == null, "Recovery after failure");

        Device revoked = new Device(); revoked.failRule = true;
        fails(() -> SoundSession.apply(revoked, true));
        check(revoked.mutations == 0 && Arrays.equals(revoked.snapshot, original), "Rule failure altered sound");
        check(SoundLevels.life(0, 15) == 3, "Silent stream should use modest level");
        check(SoundLevels.life(-1, 3) == 1, "At least one volume step");
        check(SoundLevels.life(15, 7) == 7 && SoundLevels.life(5, 0) == 0, "Clamp to device limits");
        System.out.println("PASS: repeated Dev/Life, restore, missing permission, storage failure, partial failure recovery, volume limits");
    }
}
