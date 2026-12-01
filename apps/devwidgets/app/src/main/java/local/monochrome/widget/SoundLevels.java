package local.monochrome.widget;

final class SoundLevels {
    private SoundLevels() {}
    /** Life enables sound: use saved levels, or a modest 25% when previously silent. */
    static int life(int saved, int max) {
        if (max <= 0) return 0;
        return Math.min(max, saved > 0 ? saved : Math.max(1, max / 4));
    }
}
