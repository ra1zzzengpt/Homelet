package local.monochrome.widget;
import android.graphics.*;
/** Pixel-style proportions: oversized cardinal numerals, broad hour hand, slender minute hand. */
final class ClockFace {
    private static final android.util.LruCache<String,Bitmap> CACHE=new android.util.LruCache<String,Bitmap>(2*1024*1024){
        @Override protected int sizeOf(String key,Bitmap value){return value.getByteCount();}
    };
    static synchronized Bitmap dial(String shape,String style,int size) {
        String key=shape+":"+style+":"+size;Bitmap cached=CACHE.get(key);if(cached!=null)return cached;
        Bitmap b=WidgetAppearance.surface(shape,size,size).copy(Bitmap.Config.ARGB_8888,true);
        Canvas c=new Canvas(b);Paint p=new Paint(3);p.setColor(0xff353535);p.setXfermode(new PorterDuffXfermode(PorterDuff.Mode.SRC_IN));c.drawRect(0,0,size,size,p);p.setXfermode(null);
        c.scale(size/200f,size/200f);
        if("Numeral".equals(style)) {
            p.setColor(0xffc7c7c7);p.setTypeface(Typeface.create("sans-serif-condensed",Typeface.NORMAL));p.setTextAlign(Paint.Align.CENTER);p.setTextSize(40);
            // Cardinal numerals stay inside every offered face, including clover and soft star.
            c.drawText("12",100,66,p);c.drawText("3",149,115,p);c.drawText("6",100,166,p);c.drawText("9",51,115,p);
        }
        CACHE.put(key,b);return b;
    }
    static void sizeDigital(android.widget.TextClock clock,int width,int height) {
        ClockTypography.Fit fit=ClockTypography.fit(clock.getContext(),width,height);
        clock.setTypeface(fit.typeface);clock.setFontFeatureSettings("tnum");
        clock.setTextSize(android.util.TypedValue.COMPLEX_UNIT_PX,fit.size);clock.setTextScaleX(fit.scale);
    }
}
