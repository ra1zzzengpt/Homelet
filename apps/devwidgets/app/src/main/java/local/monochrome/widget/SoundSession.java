package local.monochrome.widget;

/** Sound switching with a persistent snapshot, independent of Android for failure-path tests. */
final class SoundSession {
    interface Device {
        boolean allowed();
        int[] volumes();
        int[] maximums();
        int[] saved();
        void save(int[] levels);
        void rule(boolean dev);
        void silentRinger(boolean silent);
        void volume(int index, int value);
        void clear();
    }
    static void apply(Device device, boolean dev) {
        if (!device.allowed()) throw new SecurityException("Allow Do Not Disturb access first");
        int[] saved = device.saved();
        if (dev) {
            if (saved == null) device.save(device.volumes());
            device.rule(true);
            device.silentRinger(true);
            int count = device.maximums().length;
            for (int i=0; i<count; i++) device.volume(i, 0);
        } else {
            int[] restore = saved == null ? device.volumes() : saved;
            int[] max = device.maximums();
            device.rule(false);
            device.silentRinger(false);
            for (int i=0; i<max.length; i++) device.volume(i, SoundLevels.life(restore[i], max[i]));
            // Only discard the original levels after every restore operation succeeds.
            device.clear();
        }
    }
}
