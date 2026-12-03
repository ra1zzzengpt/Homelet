package local.monochrome.widget;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.view.View;
import android.widget.*;

public class AppearanceActivity extends Activity {
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);LinearLayout outer=PhotoUi.root(this);ScrollView scroll=new ScrollView(this);outer.addView(scroll);
        LinearLayout root=new LinearLayout(this);root.setOrientation(1);scroll.addView(root);
        PhotoUi.text(this,root,"Widget shapes",28);
        PhotoUi.text(this,root,"Try soft stars, blooms, scallops and clovers, or a simple rounded surface. Choose a shape for each widget type. All installed copies of that type update together.",14);
        row(root,"GitHub + Server","status",R.layout.widget,156);
        row(root,"Contributions · 26 weeks","calendar",R.layout.calendar_widget,82);
        row(root,"GitHub streak · 1 × 1","streak",R.layout.streak_widget,82);
        row(root,"Code / Life","modes",R.layout.modes_widget,82);
        PhotoUi.button(this,root,"Photo shapes & album",v -> startActivity(new Intent(this,PhotoSettingsActivity.class)));
        PhotoUi.button(this,root,"Done",v -> finish());
    }
    private void row(LinearLayout root,String title,String kind,int layout,int height) {
        PhotoUi.text(this,root,title,18);View preview=getLayoutInflater().inflate(layout,root,false);
        root.addView(preview,new LinearLayout.LayoutParams("status".equals(kind)?-1:PhotoUi.dp(this,"streak".equals(kind)?82:180),PhotoUi.dp(this,height)));
        android.content.SharedPreferences p=StatusWidget.prefs(this);
        if("calendar".equals(kind))((ImageView)preview.findViewById(R.id.mini_graph)).setImageBitmap(ContributionGraph.mini(p.getString("calendar",""),false));
        if("status".equals(kind))((ImageView)preview.findViewById(R.id.contributions)).setImageBitmap(ContributionGraph.bitmap(p.getString("calendar","")));
        if("streak".equals(kind)){((TextView)preview.findViewById(R.id.streak_number)).setText(StreakWidget.result(p).display());((TextView)preview.findViewById(R.id.streak_detail)).setText(StreakWidget.caption(p));}
        WidgetAppearance.preview(this,preview,kind);
        root.addView(new ShapePicker(this,WidgetAppearance.SHAPES,WidgetAppearance.shape(this,kind),shape -> {
            WidgetAppearance.save(this,kind,shape);WidgetAppearance.preview(this,preview,kind);WidgetAppearance.refresh(this);
        }));
    }
}
