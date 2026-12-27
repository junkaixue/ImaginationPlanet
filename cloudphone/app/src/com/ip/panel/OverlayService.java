package com.ip.panel;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.PixelFormat;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.SystemClock;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowManager;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.HorizontalScrollView;
import android.widget.LinearLayout;
import android.widget.RadioButton;
import android.widget.RadioGroup;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;
import org.json.JSONTokener;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicBoolean;

/**
 * The floating panel: a small draggable bubble; a tap opens the list of scripts with 开始 / 停止 /
 * 更新, the running script and its last log lines. Everything goes through the supervisor
 * (Api); when it is not running (after a reboot) 启动服务 starts it through the local adb.
 *
 * The bubble can be dragged and tapped at any time, and it stays on screen while a script
 * works: purple 脚本 when none runs, a smaller green 运行 while one does. It is in the scripts'
 * screenshots, so it is drawn in a way they can undo: pixel for pixel from a picture both sides
 * have (assets overlay_idle.png / overlay_run.png = pics/mac/zone/, made by overlay_art.py),
 * see-through everywhere but for a small opaque mark. adb_device.py finds the mark in a
 * screenshot, knows by it where the bubble is and which look it has, and computes back what
 * lies under it. The panel carries a mark of its own (overlay_panel.png): a script that sees it
 * waits for the panel to be closed. The windows' titles end in ":see:" and a tag made of the
 * three pictures (artTag): a script that has the same pictures takes the bubble out, any other
 * one hides the app for every look instead, as it does an older app. A script taps on the
 * word of a screenshot up to a second old (adb_device.LOOK_FRESH), so a tap may be on its way
 * when the panel opens: the panel takes no touch in its first PANEL_GRACE_MS.
 * The scripts tap the screen by position: before a touch on the bubble or the panel, a script
 * broadcasts ACTION_HIDE in the same shell as the touch, and the app steps aside
 * for the time asked (panel closed, bubble invisible and touch-through: window alpha 0, Android
 * 12+ passes touches through an overlay only at <= 0.8); a press under way then opens nothing.
 * Scripts announce with ACTION_HELLO that they do this; while one runs that has not, the bubble
 * is half as strong and touch-through (an older script would tap into it; such a script hides
 * it for its looks). The panel closes when a script starts.
 *
 * A script may take an input (/scripts: "input": {"kind", "value"}). Kind "fleets", the ordered
 * fortress mode's fleet order: when such a script is picked, five buttons 1-5 show under the
 * list; the fleets are tapped big ship first (no keyboard: the panel's window takes no focus),
 * and 开始 sends the order as the script's digits (0 = 舰队1), e.g. 5,2,1,4,3 as value=41032.
 *
 * Dry runs (试跑) are left out of the list until 显示试跑 in the bottom row is ticked (off
 * whenever the panel app starts): they made the list long. A script is a dry run by /scripts'
 * "dry", or, from a supervisor that does not send the field, by 试跑 in its name. The running
 * script shows in any case; a group with nothing to show has no button.
 *
 * 定时 opens the panel's second page, the supervisor's timed slots (/schedule): each a time of day
 * by Beijing's clock and tasks, scripts of the list, that run one after the other at that time.
 * A slot is switched on and off by its box, changed (改) and removed (删, tapped twice). The
 * editor: the time by buttons (no keyboard here), the days of the week it runs on (每天, or the
 * days picked one by one: the one excludes the other, and all seven picked is 每天 again), the tasks in the order they run, each with
 * ↑ ↓ to move it and ✕ to take it out, and under them the list's scripts, by group, a tap on one
 * adds it at the end. The page scrolls: it can be longer than the screen. The panel opens again
 * on the page it was closed on, a slot in the editor as it was: a script that works closes the
 * panel for its looks (see above), which is not the user's doing; 返回 leads back to the list.
 */
public class OverlayService extends Service {
    static final String ACTION_PANEL = "com.ip.panel.PANEL", ACTION_STOP = "com.ip.panel.STOP";
    static final String ACTION_HIDE = "com.ip.panel.HIDE";     // extra "ms": how long (a script's tap)
    static final String ACTION_HELLO = "com.ip.panel.HELLO";   // a script that steps around the bubble
    private static final long HELLO_LEASE_MS = 3 * 60 * 1000;   // (scripts repeat it every minute)
    private static final int POLL_MS = 3000;
    private static final String SEE_TITLE = "com.ip.panel:see:";   // + artTag (the package first: scripts
                                                                    // know the app's windows by it)
    private static final String[] ART = {"overlay_idle.png", "overlay_run.png", "overlay_panel.png"};
    private static final int PANEL_GRACE_MS = 1500;     // (more than adb_device.LOOK_FRESH and a tap's way here)
    private static final String START_SUPERVISOR = "sh /data/local/tmp/ip/start.sh";

    private WindowManager wm;
    private View bubble;
    private Bitmap idleArt, runArt, markArt, art;   // overlay_*.png; `art`: the one the bubble shows
    private String artTag;                  // which pictures these are, for the scripts (the windows' titles)
    private long panelOpenedAt;             // elapsedRealtime
    private LinearLayout panel;
    private WindowManager.LayoutParams bubbleLp, panelLp;
    private TextView status, message, logView;
    private RadioGroup list;
    private HorizontalScrollView groupScroll;
    private LinearLayout groupRow;          // one button per kind of feature (the scripts' "group")
    private Map<String, List<String[]>> groups = new LinkedHashMap<>();   // group -> [id, name, input kind
                                                                          // ("" for none), its value, "1" for a
                                                                          // dry run else ""], file order
    private boolean showDry;                // 显示试跑 is ticked: the dry runs are listed too
    private static final int MAX_TASKS = 8;     // (supervisor.py's SCHEDULE_TASKS)
    private static final String OLD_SERVICE = "服务还是旧版本，没有定时：回去点「更新」";
    private LinearLayout mainBox, schedPage, schedBox, slotList, schedRow, editRow, editBox, pickedBox, editGroups,
            editScripts, dayRow;
    private static final String[] DAY_NAMES = {"一", "二", "三", "四", "五", "六", "日"};    // (Monday first: /schedule's 1..7)
    private final boolean[] editDays = new boolean[7];      // the editor's days of the week; none picked: every day
    private boolean sentDays;               // the save under way named days (a supervisor older than them drops them)
    private ScrollView schedScroll;         // the part of the 定时 page (schedPage) that scrolls: the slots, or the editor
    private TextView schedTitle, schedHint, schedMsg, editTime;
    private Button schedUp, schedDown;      // a page of schedScroll up and down, shown while it has more than fits
    private JSONArray slots = new JSONArray();  // /schedule's slots
    private String schedNow = "";           // Beijing's clock as the supervisor read it
    private boolean editing;                // the editor is open
    private int editId = -1, editMinutes;   // the slot in the editor (-1: a new one), its time in minutes after 0:00
    private final List<String> picked = new ArrayList<>();     // its tasks (script ids) in the order they run
    private String editGroup;               // the group whose scripts the editor lists
    private static final int FLEETS = 5;
    private static final String[] SIZES = {"大", "中", "中", "小", "小"};  // the order's places
    private LinearLayout orderBox;          // the fleet order of the picked script (kind "fleets")
    private TextView orderText;
    private String order = "";              // the fleets tapped so far, as the script's digits, big ship first
    private boolean orderTapped;            // by the user, since the last start: it stays as tapped whatever
                                            // script is picked; else the box follows the supervisor's value
    private boolean loaded, jumpToRunning;  // the list was read / show the running script's group next
    private boolean rendering;              // (checks made by render() are not the user's pick)
    private String groupShown, selected, codeSeen;   // the group on screen, the script picked, the code version
    private Button startSupervisor;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private final ExecutorService poller = Executors.newSingleThreadExecutor();   // status, list
    private final ExecutorService actions = Executors.newCachedThreadPool();     // 开始/停止/更新/启动服务:
                                                                                 // 停止 never waits for 更新
    private final AtomicBoolean polling = new AtomicBoolean();
    private boolean panelShown, destroyed, known;   // known: a status was read since the start
    private String running;
    private double runningSince;    // the run's start (/status "since", epoch seconds: this phone's clock)

    private long hiddenUntil, helloAt;  // elapsedRealtime: hidden for a script's touch / the last HELLO
    private long helloWall;             // currentTimeMillis of that HELLO (to tell whose run sent it)
    private final Runnable unhide = this::applyBubble;
    private final BroadcastReceiver hideReceiver = new BroadcastReceiver() {
        @Override
        public void onReceive(Context c, Intent i) {
            if (ACTION_HELLO.equals(i.getAction())) {
                helloAt = SystemClock.elapsedRealtime();
                helloWall = System.currentTimeMillis();
                applyBubble();
            } else {
                hideFor(i.getIntExtra("ms", 1500));
            }
        }
    };

    private final Runnable poll = new Runnable() {     // always: the bubble follows the state
        @Override
        public void run() {
            refreshStatus();
            ui.postDelayed(this, POLL_MS);
        }
    };

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }

    @Override
    public void onCreate() {
        super.onCreate();
        foreground();
        wm = (WindowManager) getSystemService(WINDOW_SERVICE);
        idleArt = art(ART[0]);
        runArt = art(ART[1]);
        markArt = art(ART[2]);
        art = idleArt;
        artTag = artTag();
        buildBubble();
        buildPanel();
        IntentFilter f = new IntentFilter(ACTION_HIDE);
        f.addAction(ACTION_HELLO);
        if (Build.VERSION.SDK_INT >= 33) {
            registerReceiver(hideReceiver, f, RECEIVER_EXPORTED);    // (the scripts send it from the shell)
        } else {
            registerReceiver(hideReceiver, f);
        }
        ui.post(poll);
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        String a = intent == null ? null : intent.getAction();
        if (ACTION_PANEL.equals(a) && !panelShown) {
            togglePanel();
        } else if (ACTION_STOP.equals(a)) {
            action("/stop", 300000);       // (a script ends after the step in hand: up to 4 min)
        }
        return START_STICKY;
    }

    @Override
    public void onDestroy() {
        destroyed = true;                   // (late network callbacks are dropped)
        unregisterReceiver(hideReceiver);
        ui.removeCallbacksAndMessages(null);
        poller.shutdownNow();
        actions.shutdownNow();
        if (panelShown) {
            wm.removeView(panel);
            panelShown = false;
        }
        wm.removeView(bubble);
        super.onDestroy();
    }

    /** Run on the UI thread unless the service is gone. */
    private void onUi(Runnable r) {
        ui.post(() -> {
            if (!destroyed) {
                r.run();
            }
        });
    }

    private void foreground() {
        String ch = "panel";
        NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        Notification.Builder b;
        if (Build.VERSION.SDK_INT >= 26) {
            nm.createNotificationChannel(new NotificationChannel(ch, "星球脚本", NotificationManager.IMPORTANCE_LOW));
            b = new Notification.Builder(this, ch);
        } else {
            b = new Notification.Builder(this);
        }
        b.setContentTitle("星球脚本").setContentText("点小圆点或这里打开面板，也可以直接停止")
                .setSmallIcon(android.R.drawable.ic_media_play)
                .setContentIntent(selfIntent(ACTION_PANEL, 1))
                .addAction(new Notification.Action.Builder(null, "打开面板", selfIntent(ACTION_PANEL, 1)).build())
                .addAction(new Notification.Action.Builder(null, "停止", selfIntent(ACTION_STOP, 2)).build());
        startForeground(1, b.build());
    }

    private PendingIntent selfIntent(String action, int code) {
        Intent i = new Intent(this, OverlayService.class).setAction(action);
        return PendingIntent.getService(this, code, i, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    }

    private int dp(float v) {
        return (int) TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v, getResources().getDisplayMetrics());
    }

    private static int overlayType() {
        return Build.VERSION.SDK_INT >= 26 ? WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
                : WindowManager.LayoutParams.TYPE_PHONE;
    }

    // ------------------------------------------------------------------ bubble
    /** A picture of the assets, to be drawn pixel for pixel (no scaling by the screen's density):
     *  the scripts take these very pixels out of their screenshots. */
    private Bitmap art(String name) {
        BitmapFactory.Options o = new BitmapFactory.Options();
        o.inScaled = false;
        try (InputStream in = getAssets().open(name)) {
            Bitmap b = BitmapFactory.decodeStream(in, null, o);
            b.setDensity(Bitmap.DENSITY_NONE);
            return b;
        } catch (IOException e) {
            throw new IllegalStateException(name, e);
        }
    }

    /** The first 8 hex digits of the SHA-1 of the three picture files, in ART's order: what
     *  adb_device._overlay_art makes of the scripts' copies. */
    private String artTag() {
        try {
            MessageDigest sha = MessageDigest.getInstance("SHA-1");
            byte[] buf = new byte[8192];
            for (String name : ART) {
                try (InputStream in = getAssets().open(name)) {
                    for (int n; (n = in.read(buf)) > 0; ) {
                        sha.update(buf, 0, n);
                    }
                }
            }
            StringBuilder hex = new StringBuilder();
            for (byte b : sha.digest()) {
                hex.append(String.format("%02x", b));
            }
            return hex.substring(0, 8);
        } catch (Exception e) {
            throw new IllegalStateException(e);
        }
    }

    /** The radius of what `picture` shows, from its middle: the widest row of pixels that are
     *  not fully transparent. */
    private static int discRadius(Bitmap picture) {
        int w = picture.getWidth(), h = picture.getHeight(), widest = 0;
        int[] row = new int[w];
        for (int y = 0; y < h; y++) {
            picture.getPixels(row, 0, w, 0, y, w, 1);
            int first = -1, last = -1;
            for (int x = 0; x < w; x++) {
                if ((row[x] >>> 24) != 0) {
                    first = first < 0 ? x : first;
                    last = x;
                }
            }
            widest = Math.max(widest, first < 0 ? 0 : last - first + 1);
        }
        return (widest + 1) / 2;
    }

    /** A view that shows `picture` (the bubble: whichever `art` is) as it is. */
    private View pictureView(Bitmap picture) {
        return new View(this) {
            @Override
            protected void onDraw(Canvas c) {
                c.drawBitmap(picture != null ? picture : art, 0, 0, null);
            }
        };
    }

    private void buildBubble() {
        bubble = pictureView(null);
        // (one size for both looks: see overlay_art.py)
        bubbleLp = new WindowManager.LayoutParams(idleArt.getWidth(), idleArt.getHeight(), overlayType(),
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE, PixelFormat.TRANSLUCENT);
        bubbleLp.setTitle(SEE_TITLE + artTag);
        bubbleLp.gravity = Gravity.TOP | Gravity.START;
        bubbleLp.x = getResources().getDisplayMetrics().widthPixels - idleArt.getWidth() - dp(4);   // top right
        bubbleLp.y = dp(4);
        bubble.setOnTouchListener(new View.OnTouchListener() {
            float downX, downY;
            int startX, startY;
            boolean moved, mine;            // mine: the touch began on the bubble's disc

            @Override
            public boolean onTouch(View v, MotionEvent e) {
                switch (e.getAction()) {
                    case MotionEvent.ACTION_DOWN:
                        // (the window is as large as the larger look: beside the smaller one's disc
                        // a touch is not the bubble's, it opens and drags nothing. The rest of
                        // such a touch comes here all the same: this view is the window's root)
                        float cx = e.getX() - v.getWidth() / 2f, cy = e.getY() - v.getHeight() / 2f;
                        int r = discRadius(art) + dp(2);
                        mine = cx * cx + cy * cy <= r * r;
                        if (!mine) {
                            return false;
                        }
                        downX = e.getRawX();
                        downY = e.getRawY();
                        startX = bubbleLp.x;
                        startY = bubbleLp.y;
                        moved = false;
                        return true;
                    case MotionEvent.ACTION_MOVE:
                        if (!mine) {
                            return false;
                        }
                        int dx = (int) (e.getRawX() - downX), dy = (int) (e.getRawY() - downY);
                        if (Math.abs(dx) + Math.abs(dy) > dp(6)) {
                            moved = true;
                        }
                        bubbleLp.x = startX + dx;
                        bubbleLp.y = startY + dy;
                        wm.updateViewLayout(bubble, bubbleLp);
                        return true;
                    case MotionEvent.ACTION_UP:
                        // (a press under way when a script's HIDE came opens nothing)
                        if (mine && !moved && SystemClock.elapsedRealtime() >= hiddenUntil) {
                            togglePanel();
                        }
                        return true;
                    default:
                        return false;
                }
            }
        });
        wm.addView(bubble, bubbleLp);
    }

    /** Green "运行" while a script runs, purple "脚本" otherwise. */
    private void updateBubble() {
        Bitmap now = running != null ? runArt : idleArt;
        if (now != art) {
            art = now;
            bubble.invalidate();
        }
        applyBubble();
    }

    /** Alpha and touchability for the state: hidden for a script's touch; shown as its picture
     *  is (the window's alpha 1: only then a script can take it out of a screenshot); half of
     *  that and touch-through while a script runs that has not said HELLO. */
    private void applyBubble() {
        if (destroyed) {
            return;
        }
        long now = SystemClock.elapsedRealtime();
        // the running script said HELLO: within the lease, and after it started (the supervisor's
        // clock is this phone's; a HELLO from the script before it does not count, one that came
        // before the poll noticed the new run does)
        boolean hidden = now < hiddenUntil, run = running != null,
                avoids = helloAt > 0 && now - helloAt < HELLO_LEASE_MS && helloWall >= (long) (runningSince * 1000);
        boolean touchable = !hidden && (!run || avoids);
        float alpha = hidden ? 0f : touchable ? 1f : 0.5f;
        int flags = touchable ? bubbleLp.flags & ~WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE
                : bubbleLp.flags | WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE;
        if (alpha != bubbleLp.alpha || flags != bubbleLp.flags) {
            bubbleLp.alpha = alpha;         // (the window's alpha counts for touches, not the view's)
            bubbleLp.flags = flags;
            wm.updateViewLayout(bubble, bubbleLp);
        }
    }

    /** A script is about to touch where the bubble or the panel is: out of its way for `ms`. */
    private void hideFor(int ms) {
        if (destroyed) {
            return;
        }
        if (panelShown) {
            togglePanel();
        }
        int span = Math.max(200, Math.min(ms, 10000));
        hiddenUntil = SystemClock.elapsedRealtime() + span;
        applyBubble();
        ui.removeCallbacks(unhide);
        ui.postDelayed(unhide, span + 50);
    }

    // ------------------------------------------------------------------ panel
    private Button button(String text, View.OnClickListener l) {
        Button b = new Button(this);
        b.setText(text);
        b.setTextSize(13);
        b.setAllCaps(false);
        b.setOnClickListener(l);
        return b;
    }

    /** A button narrow enough for six in a row of the panel. */
    private Button small(Button b) {
        b.setMinWidth(0);
        b.setMinimumWidth(0);
        b.setPadding(0, b.getPaddingTop(), 0, b.getPaddingBottom());
        return b;
    }

    private TextView text(int color, int size) {
        TextView t = new TextView(this);
        t.setTextColor(color);
        t.setTextSize(size);
        return t;
    }

    private void buildPanel() {
        panel = new LinearLayout(this) {
            @Override
            public boolean dispatchTouchEvent(MotionEvent e) {
                // (a script's tap that was on its way when the panel opened: taken, for nothing)
                return SystemClock.elapsedRealtime() < panelOpenedAt + PANEL_GRACE_MS || super.dispatchTouchEvent(e);
            }
        };
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setPadding(dp(12), dp(10), dp(12), dp(10));
        GradientDrawable bg = new GradientDrawable();
        bg.setCornerRadius(dp(12));
        bg.setColor(0xEE1E1B2E);
        panel.setBackground(bg);

        // (the panel's mark: by it a script's screenshot tells that the panel is open)
        panel.addView(pictureView(markArt), new LinearLayout.LayoutParams(markArt.getWidth(), markArt.getHeight()));
        TextView title = text(Color.WHITE, 16);
        title.setText("星球脚本");
        panel.addView(title);
        status = text(0xFFB8F5C8, 12);
        panel.addView(status);
        mainBox = new LinearLayout(this);   // the list's page; 定时 shows schedPage in its place
        mainBox.setOrientation(LinearLayout.VERTICAL);
        panel.addView(mainBox);

        groupScroll = new HorizontalScrollView(this);
        groupRow = new LinearLayout(this);
        groupScroll.addView(groupRow);
        mainBox.addView(groupScroll);
        list = new RadioGroup(this);
        list.setOnCheckedChangeListener((g, id) -> {
            View v = g.findViewById(id);
            if (v != null && !rendering) {
                selected = (String) v.getTag();
                showInput();
            }
        });
        mainBox.addView(list);

        orderBox = new LinearLayout(this);
        orderBox.setOrientation(LinearLayout.VERTICAL);
        orderText = text(0xFFFFE9A8, 12);
        orderBox.addView(orderText);
        LinearLayout pick = new LinearLayout(this);
        for (int i = 0; i < FLEETS; i++) {
            int fleet = i;
            pick.addView(small(button(String.valueOf(i + 1), v -> pickFleet(fleet))),
                    new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f));
        }
        pick.addView(small(button("重选", v -> {
            order = "";
            orderTapped = true;
            showOrder();
        })), new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1.6f));
        orderBox.addView(pick);
        orderBox.setVisibility(View.GONE);
        mainBox.addView(orderBox);

        LinearLayout row = new LinearLayout(this);      // (four in the panel's width: each a quarter)
        LinearLayout.LayoutParams quarter = new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f);
        row.addView(button("开始", v -> startSelected()), quarter);
        row.addView(button("停止", v -> action("/stop", 300000)), quarter);
        row.addView(button("更新", v -> action("/update", 2100000)), quarter);   // (two downloads, checkout, a graceful stop, the game)
        row.addView(button("定时", v -> showSchedule(true)), quarter);
        mainBox.addView(row);

        message = text(0xFFFFD27F, 12);     // the last action's answer: stays until the next action
        mainBox.addView(message);
        logView = text(0xFFCCCCCC, 10);
        logView.setMaxLines(6);
        mainBox.addView(logView);

        LinearLayout row2 = new LinearLayout(this);
        startSupervisor = button("启动服务", v -> startSupervisor());
        startSupervisor.setVisibility(View.GONE);
        row2.addView(startSupervisor);
        row2.addView(button("收起", v -> togglePanel()));
        row2.addView(button("退出浮窗", v -> stopSelf()));
        // (in this row, not in one of its own: with jx's longest list and the fleet order box the
        // panel already reaches the bottom of a 640 dp screen, and it does not scroll)
        CheckBox dryBox = new CheckBox(this);
        dryBox.setText("显示试跑");
        dryBox.setTextColor(0xFFB0B0C8);
        dryBox.setTextSize(12);
        dryBox.setOnCheckedChangeListener((b, on) -> {
            showDry = on;
            render(groupShown);             // (also while the list is being read anew: what is shown follows the box)
        });
        row2.addView(dryBox);
        mainBox.addView(row2);
        buildSchedule();

        panelLp = new WindowManager.LayoutParams(dp(300), WindowManager.LayoutParams.WRAP_CONTENT, overlayType(),
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE, PixelFormat.TRANSLUCENT);
        panelLp.setTitle(SEE_TITLE + artTag);
        panelLp.gravity = Gravity.TOP | Gravity.START;
    }

    /** Where the panel's top is: at the bubble's height; with the 定时 page at the top of the
     *  screen, since that page's scrolled part is sized by what a whole screen leaves: a panel
     *  that begins lower would have its buttons below the screen's end unless the system moves
     *  it up. */
    private int panelY() {
        return schedPage.getVisibility() == View.VISIBLE ? 0 : Math.max(0, bubbleLp.y - dp(40));
    }

    private void togglePanel() {
        if (panelShown) {
            wm.removeView(panel);
            panelShown = false;
            return;
        }
        panelLp.x = dp(8);
        panelLp.y = panelY();
        // (it opens on the page it was closed on, the editor as it was: while a script works the
        // panel is closed for the script's looks every dozen seconds, not by the user)
        if (schedPage.getVisibility() == View.VISIBLE && !editing) {
            loadSchedule();
        }
        wm.addView(panel, panelLp);
        panelShown = true;
        panelOpenedAt = SystemClock.elapsedRealtime();
        jumpToRunning = true;
        loadScripts();
        refreshStatus();
    }

    // ------------------------------------------------------------------ 定时
    private void buildSchedule() {
        // The page: its title, a part that scrolls (the slots, or the editor) and under it the message
        // and the buttons, which stay in sight however long that part is. (All of it used to scroll as
        // one: the editor with a group's scripts is longer than the screen, 保存 lay below its end and
        // nothing on the page said that it scrolls: "界面太长，也不能下拉".)
        schedPage = new LinearLayout(this);
        schedPage.setOrientation(LinearLayout.VERTICAL);
        schedTitle = text(Color.WHITE, 14);
        schedPage.addView(schedTitle);
        schedBox = new LinearLayout(this);
        schedBox.setOrientation(LinearLayout.VERTICAL);
        schedHint = text(0xFFB0B0C8, 11);
        schedHint.setText("到点后按顺序一个一个跑，前一个结束才跑下一个；全部跑完，回到之前在跑的脚本。"
                + "一直跑不停的脚本（要塞、搜宝箱）放最后。");
        schedBox.addView(schedHint);
        slotList = new LinearLayout(this);
        slotList.setOrientation(LinearLayout.VERTICAL);
        schedBox.addView(slotList);

        editBox = new LinearLayout(this);
        editBox.setOrientation(LinearLayout.VERTICAL);
        editTime = text(0xFFFFE9A8, 18);
        editBox.addView(editTime);
        LinearLayout clock = new LinearLayout(this);
        String[] labels = {"时-", "时+", "分-5", "分-1", "分+1", "分+5"};
        int[] steps = {-60, 60, -5, -1, 1, 5};
        for (int i = 0; i < labels.length; i++) {
            int step = steps[i];
            clock.addView(small(button(labels[i], v -> {
                editMinutes = ((editMinutes + step) % 1440 + 1440) % 1440;
                renderSchedule();
            })), new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f));
        }
        editBox.addView(clock);
        TextView which = text(Color.WHITE, 12);
        which.setText("哪几天跑（选了日子就不是「每天」）：");
        editBox.addView(which);
        dayRow = new LinearLayout(this);
        editBox.addView(dayRow);
        TextView order = text(Color.WHITE, 12);
        order.setText("任务：从上到下依次跑，↑ ↓ 调顺序，✕ 去掉");
        editBox.addView(order);
        pickedBox = new LinearLayout(this);
        pickedBox.setOrientation(LinearLayout.VERTICAL);
        editBox.addView(pickedBox);
        TextView add = text(0xFFB0B0C8, 12);
        add.setText("点下面的脚本，加到最后：");
        editBox.addView(add);
        HorizontalScrollView gs = new HorizontalScrollView(this);
        editGroups = new LinearLayout(this);
        gs.addView(editGroups);
        editBox.addView(gs);
        editScripts = new LinearLayout(this);
        editScripts.setOrientation(LinearLayout.VERTICAL);
        editBox.addView(editScripts);
        schedBox.addView(editBox);

        schedScroll = new ScrollView(this);
        schedScroll.setScrollbarFadingEnabled(false);       // (its bar stays: it says that there is more)
        schedScroll.addView(schedBox);
        // (height 0 and a weight: what the title, the message and the buttons leave of the screen, and
        // no more than its content when that is shorter)
        schedPage.addView(schedScroll, new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));
        schedMsg = text(0xFFFFD27F, 12);
        schedPage.addView(schedMsg);
        // (▲ ▼ keep their width at the row's end; the page's own two buttons share the rest, so a
        // larger font or a narrower screen cannot push ▲ ▼ out of the panel)
        LinearLayout foot = new LinearLayout(this);
        LinearLayout.LayoutParams share = new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f);
        editRow = new LinearLayout(this);
        editRow.addView(small(button("保存", v -> saveSlot())), share);
        editRow.addView(small(button("取消", v -> {
            editing = false;
            schedMsg.setText("");
            schedScroll.scrollTo(0, 0);
            renderSchedule();
        })), share);
        foot.addView(editRow, share);
        schedRow = new LinearLayout(this);
        schedRow.addView(small(button("添加时段", v -> edit(null))), share);
        schedRow.addView(small(button("返回", v -> showSchedule(false))), share);
        foot.addView(schedRow, share);
        // (a drag scrolls the part above; these do it by a tap, for a touch that the drag does not get through)
        schedUp = small(button("▲", v -> schedScroll.smoothScrollBy(0, -schedScroll.getHeight() * 3 / 4)));
        schedDown = small(button("▼", v -> schedScroll.smoothScrollBy(0, schedScroll.getHeight() * 3 / 4)));
        foot.addView(schedUp, narrow());
        foot.addView(schedDown, narrow());
        schedPage.addView(foot);
        View.OnLayoutChangeListener fits = (v, l, t, r, b, ol, ot, or, ob) -> {
            // (invisible, not gone: the row keeps its height, so this causes no layout of its own)
            int shown = schedBox.getHeight() > schedScroll.getHeight() ? View.VISIBLE : View.INVISIBLE;
            schedUp.setVisibility(shown);
            schedDown.setVisibility(shown);
        };
        schedScroll.addOnLayoutChangeListener(fits);
        schedBox.addOnLayoutChangeListener(fits);
        schedPage.setVisibility(View.GONE);
        panel.addView(schedPage);
    }

    /** The 定时 page in place of the list (`on`), or the list again. */
    private void showSchedule(boolean on) {
        mainBox.setVisibility(on ? View.GONE : View.VISIBLE);
        schedPage.setVisibility(on ? View.VISIBLE : View.GONE);
        panelLp.y = panelY();
        if (panelShown) {
            wm.updateViewLayout(panel, panelLp);
        }
        if (!on) {
            return;
        }
        editing = false;
        schedMsg.setText("");
        schedScroll.scrollTo(0, 0);
        renderSchedule();
        loadSchedule();
        if (!loaded) {
            loadScripts();                  // (the editor lists the scripts)
        }
    }

    private void loadSchedule() {
        poller.execute(() -> {
            try {
                JSONObject r = new JSONObject(Api.get("/schedule"));
                onUi(() -> takeSchedule(r, null));
            } catch (Exception e) {
                onUi(() -> schedMsg.setText("定时读不到: " + e.getMessage()));
            }
        });
    }

    /** A /schedule answer: the slots as they are now; `result`: what a change answered. */
    private void takeSchedule(JSONObject r, String result) {
        boolean has = r != null && r.optJSONArray("slots") != null;     // (a supervisor older than this: {"error"})
        if (has) {
            slots = r.optJSONArray("slots");
            schedNow = r.optString("now", "");
        }
        boolean saved = "ok".equals(result);
        if (saved) {
            if (editing) {                  // (a slot's box and 删 answer "ok" as well: the list stays where it is)
                schedScroll.scrollTo(0, 0);
            }
            editing = false;
        }
        // (days sent to a supervisor that does not know them: it saved the slot for every day)
        boolean dropped = saved && sentDays && has && slots.length() > 0
                && slots.optJSONObject(0) != null && !slots.optJSONObject(0).has("days");
        sentDays = false;
        schedMsg.setText(!has && r != null ? OLD_SERVICE
                : dropped ? "已保存，但服务还是旧版本，不认星期（会每天跑）：回去点「更新」"
                : result == null ? "" : saved ? "已保存" : result);
        renderSchedule();
    }

    /** "每天", or "周二三四五六日": the days of /schedule's slot (1 = Monday; none: every day). */
    private static String daysLabel(JSONArray days) {
        StringBuilder t = new StringBuilder();
        for (int i = 0; days != null && i < days.length(); i++) {
            int d = days.optInt(i);
            if (d >= 1 && d <= 7) {
                t.append(DAY_NAMES[d - 1]);
            }
        }
        return t.length() == 0 ? "每天" : "周" + t;
    }

    /** A change to the slots; the answer carries them as they are afterwards. */
    private void schedulePost(String path) {
        schedMsg.setText("请稍候…");
        actions.execute(() -> {
            JSONObject r = null;
            String msg;
            try {
                r = new JSONObject(Api.post(path, 10000));
                msg = r.optString("result", "出错: " + r.optString("error"));
            } catch (Exception e) {
                msg = "出错: " + e.getMessage();
            }
            JSONObject reply = r;
            String m = msg;
            onUi(() -> takeSchedule(reply, m));
        });
    }

    private static String joined(JSONArray a, String between) {
        StringBuilder t = new StringBuilder();
        for (int i = 0; a != null && i < a.length(); i++) {
            t.append(i == 0 ? "" : between).append(a.optString(i));
        }
        return t.toString();
    }

    private LinearLayout.LayoutParams narrow() {
        return new LinearLayout.LayoutParams(dp(38), LinearLayout.LayoutParams.WRAP_CONTENT);
    }

    /** The slots, each with its box (on / off), 改 and 删; or the editor. */
    private void renderSchedule() {
        schedTitle.setText("定时（北京时间" + (schedNow.isEmpty() ? "" : "，现在 " + schedNow) + "）");
        schedHint.setVisibility(editing ? View.GONE : View.VISIBLE);
        slotList.setVisibility(editing ? View.GONE : View.VISIBLE);
        schedRow.setVisibility(editing ? View.GONE : View.VISIBLE);
        editRow.setVisibility(editing ? View.VISIBLE : View.GONE);
        editBox.setVisibility(editing ? View.VISIBLE : View.GONE);
        if (editing) {
            renderEditor();
            return;
        }
        slotList.removeAllViews();
        if (slots.length() == 0) {
            TextView none = text(0xFFCCCCCC, 12);
            none.setText("还没有定时。点「添加时段」。");
            slotList.addView(none);
        }
        for (int i = 0; i < slots.length(); i++) {
            JSONObject s = slots.optJSONObject(i);
            if (s == null) {
                continue;
            }
            int id = s.optInt("id");
            boolean on = s.optBoolean("on");
            LinearLayout r = new LinearLayout(this);
            r.setGravity(Gravity.CENTER_VERTICAL);
            CheckBox box = new CheckBox(this);
            box.setChecked(on);
            box.setOnCheckedChangeListener((b, c) -> schedulePost("/schedule?op=on&id=" + id + "&on=" + (c ? "1" : "0")));
            r.addView(box);
            TextView t = text(on ? Color.WHITE : 0xFF8A8AA0, 13);
            t.setText(s.optString("time") + "  " + daysLabel(s.optJSONArray("days")) + "  "
                    + joined(s.optJSONArray("names"), " → "));
            r.addView(t, new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f));
            r.addView(small(button("改", v -> edit(s))), narrow());
            Button del = small(button("删", null));
            del.setOnClickListener(v -> {       // (twice: a slot is not lost to one stray tap)
                if ("确认".contentEquals(del.getText())) {
                    schedulePost("/schedule?op=delete&id=" + id);
                } else {
                    del.setText("确认");
                }
            });
            r.addView(del, narrow());
            slotList.addView(r);
        }
    }

    /** The editor on slot `s`, or on a new one (null: 00:05, no task yet). */
    private void edit(JSONObject s) {
        editing = true;
        editId = s == null ? -1 : s.optInt("id", -1);
        editMinutes = 5;
        picked.clear();
        java.util.Arrays.fill(editDays, false);
        JSONArray ds = s == null ? null : s.optJSONArray("days");
        for (int i = 0; ds != null && i < ds.length(); i++) {
            int d = ds.optInt(i);
            if (d >= 1 && d <= 7) {
                editDays[d - 1] = true;
            }
        }
        if (s != null) {
            String[] hm = s.optString("time").split(":");
            try {
                editMinutes = Integer.parseInt(hm[0]) * 60 + Integer.parseInt(hm[1]);
            } catch (RuntimeException e) {
                editMinutes = 5;
            }
            JSONArray ts = s.optJSONArray("tasks");
            for (int i = 0; ts != null && i < ts.length(); i++) {
                picked.add(ts.optString(i));
            }
        }
        schedMsg.setText("");
        schedScroll.scrollTo(0, 0);
        renderSchedule();
    }

    private void renderEditor() {
        editTime.setText(String.format("时间 %02d:%02d（北京时间）", editMinutes / 60, editMinutes % 60));
        // the days: 每天 while none is picked; a day picked puts 每天 out, all seven are 每天 again
        dayRow.removeAllViews();
        int pickedDays = 0;
        for (boolean d : editDays) {
            pickedDays += d ? 1 : 0;
        }
        Button all = small(button("每天", v -> {
            java.util.Arrays.fill(editDays, false);
            renderEditor();
        }));
        all.setAlpha(pickedDays == 0 ? 1f : 0.4f);
        dayRow.addView(all, new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1.7f));
        for (int d = 0; d < 7; d++) {
            int day = d;
            Button b = small(button(DAY_NAMES[d], v -> {
                editDays[day] = !editDays[day];
                boolean whole = true;
                for (boolean x : editDays) {
                    whole &= x;
                }
                if (whole) {
                    java.util.Arrays.fill(editDays, false);
                }
                renderEditor();
            }));
            b.setAlpha(editDays[d] ? 1f : 0.4f);
            dayRow.addView(b, new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f));
        }
        pickedBox.removeAllViews();
        if (picked.isEmpty()) {
            TextView none = text(0xFFCCCCCC, 12);
            none.setText("还没选任务");
            pickedBox.addView(none);
        }
        for (int i = 0; i < picked.size(); i++) {
            int at = i;
            String[] it = entry(picked.get(i));
            LinearLayout r = new LinearLayout(this);
            r.setGravity(Gravity.CENTER_VERTICAL);
            TextView t = text(Color.WHITE, 13);
            t.setText((i + 1) + ". " + (it == null ? picked.get(i) : it[1]));
            r.addView(t, new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f));
            r.addView(small(button("↑", v -> moveTask(at, -1))), narrow());
            r.addView(small(button("↓", v -> moveTask(at, 1))), narrow());
            r.addView(small(button("✕", v -> {
                picked.remove(at);
                renderEditor();
            })), narrow());
            pickedBox.addView(r);
        }
        if (editGroup == null || !hasListed(editGroup)) {
            editGroup = null;
            for (String g : groups.keySet()) {
                if (hasListed(g)) {
                    editGroup = g;
                    break;
                }
            }
        }
        editGroups.removeAllViews();
        for (String g : groups.keySet()) {
            if (!hasListed(g)) {
                continue;
            }
            Button b = button(g, v -> {
                editGroup = g;
                renderEditor();
            });
            b.setAlpha(g.equals(editGroup) ? 1f : 0.55f);
            editGroups.addView(b);
        }
        editScripts.removeAllViews();
        List<String[]> items = editGroup == null ? null : groups.get(editGroup);
        for (int j = 0; items != null && j < items.size(); j++) {
            String[] it = items.get(j);
            if (!listed(it)) {
                continue;
            }
            boolean in = picked.contains(it[0]);
            TextView t = text(in ? 0xFF8A8AA0 : 0xFFB8F5C8, 13);
            t.setText((in ? "✓ " : "＋ ") + it[1]);
            t.setPadding(dp(4), dp(7), dp(4), dp(7));
            t.setOnClickListener(v -> {
                if (picked.contains(it[0])) {
                    schedMsg.setText("已经在任务里了");
                } else if (picked.size() >= MAX_TASKS) {
                    schedMsg.setText("一个时段最多 " + MAX_TASKS + " 个任务");
                } else {
                    picked.add(it[0]);
                    schedMsg.setText("");
                }
                renderEditor();
            });
            editScripts.addView(t);
        }
    }

    /** The task at `at` one place up (-1) or down (1) in the order. */
    private void moveTask(int at, int by) {
        int to = at + by;
        if (at >= 0 && at < picked.size() && to >= 0 && to < picked.size()) {
            String task = picked.get(at);
            picked.set(at, picked.get(to));
            picked.set(to, task);
        }
        renderEditor();
    }

    private void saveSlot() {
        if (picked.isEmpty()) {
            schedMsg.setText("至少选一个任务");
            return;
        }
        StringBuilder ids = new StringBuilder();
        for (String id : picked) {
            ids.append(ids.length() == 0 ? "" : ",").append(id);
        }
        StringBuilder days = new StringBuilder();
        for (int d = 0; d < 7; d++) {
            if (editDays[d]) {
                days.append(days.length() == 0 ? "" : ",").append(d + 1);
            }
        }
        sentDays = days.length() > 0;
        try {
            schedulePost("/schedule?op=save" + (editId >= 0 ? "&id=" + editId : "")
                    + "&time=" + Api.enc(String.format("%02d:%02d", editMinutes / 60, editMinutes % 60))
                    + "&tasks=" + Api.enc(ids.toString())
                    + "&days=" + Api.enc(sentDays ? days.toString() : "all"));
        } catch (Exception e) {
            schedMsg.setText("出错: " + e.getMessage());
        }
    }

    // ------------------------------------------------------------------ supervisor
    private void loadScripts() {
        poller.execute(() -> {
            try {
                Map<String, List<String[]>> m = parseScripts(Api.get("/scripts"));
                onUi(() -> {
                    groups = m;
                    loaded = true;
                    String g = jumpToRunning ? groupOf(running) : null;
                    jumpToRunning = false;
                    if (g == null) {
                        g = groupShown != null && groups.containsKey(groupShown) ? groupShown
                                : groups.isEmpty() ? null : groups.keySet().iterator().next();
                    }
                    render(g);
                    if (editing) {
                        renderEditor();     // (its names and groups come from this list)
                    }
                });
            } catch (Exception e) {
                onUi(() -> {
                    loaded = false;
                    groups = new LinkedHashMap<>();
                    render(null);
                    message.setText("脚本列表读不到: " + e.getMessage());
                });
            }
        });
    }

    /**
     * /scripts: [{"id", "name", "group", "input"?, "dry"?}] (a supervisor of 847be53: {"groups":
     * [{"name", "items"}]}; a failure: {"error"}) into group -> [id, name, input kind, input value,
     * dry] in file order; malformed entries are skipped. "input": {"kind", "value"}, from
     * supervisors that know it; a kind this panel does not know is started without a value, as by
     * an older panel. "dry": true for a dry run; a supervisor that does not send it: 试跑 in the name.
     */
    private static Map<String, List<String[]>> parseScripts(String body) throws Exception {
        Object v = new JSONTokener(body).nextValue();
        JSONArray items = new JSONArray();
        if (v instanceof JSONArray) {
            items = (JSONArray) v;
        } else if (v instanceof JSONObject && ((JSONObject) v).has("groups")) {
            JSONArray gs = ((JSONObject) v).optJSONArray("groups");
            for (int i = 0; gs != null && i < gs.length(); i++) {
                JSONObject g = gs.optJSONObject(i);
                JSONArray its = g == null ? null : g.optJSONArray("items");
                for (int j = 0; its != null && j < its.length(); j++) {
                    JSONObject it = its.optJSONObject(j);
                    if (it != null) {
                        items.put(new JSONObject(it.toString()).put("group", g.optString("name", "")));
                    }
                }
            }
        } else if (v instanceof JSONObject) {
            throw new Exception(((JSONObject) v).optString("error", "unexpected answer"));
        } else {
            throw new Exception("unexpected answer");
        }
        Map<String, List<String[]>> m = new LinkedHashMap<>();
        for (int i = 0; i < items.length(); i++) {
            JSONObject it = items.optJSONObject(i);
            if (it == null || it.isNull("id") || it.optString("id", "").isEmpty()) {
                continue;
            }
            String id = it.optString("id");
            String name = it.isNull("name") ? id : it.optString("name", id);
            String group = it.isNull("group") || it.optString("group", "").isEmpty() ? "脚本" : it.optString("group");
            List<String[]> list = m.get(group);
            if (list == null) {
                list = new ArrayList<>();
                m.put(group, list);
            }
            JSONObject in = it.optJSONObject("input");
            boolean dry = it.has("dry") ? it.optBoolean("dry", false) : name.contains("试跑");
            list.add(new String[]{id, name, in == null ? "" : in.optString("kind", ""),
                    in == null ? "" : in.optString("value", ""), dry ? "1" : ""});
        }
        return m;
    }

    /** The entry [id, name, input kind, input value, dry] of script `id`, or null. */
    private String[] entry(String id) {
        for (List<String[]> items : groups.values()) {
            for (String[] it : items) {
                if (it[0].equals(id)) {
                    return it;
                }
            }
        }
        return null;
    }

    /** A whole fleet order: FLEETS digits from 0, each once. */
    private static boolean wholeOrder(String o) {
        if (o == null || o.length() != FLEETS) {
            return false;
        }
        for (int i = 0; i < FLEETS; i++) {
            if (o.indexOf((char) ('0' + i)) < 0) {
                return false;
            }
        }
        return true;
    }

    /** The order box for the script that is checked in the list: shown when it takes a fleet
     *  order. It shows the order the supervisor has (the one such a script was started with
     *  last, wherever from) until the user taps one; a tapped order is the user's and stays,
     *  whatever script or group is picked meanwhile, until a start was sent with it. */
    private void showInput() {
        View v = list.findViewById(list.getCheckedRadioButtonId());
        String[] it = v == null ? null : entry((String) v.getTag());
        boolean fleets = it != null && "fleets".equals(it[2]);
        orderBox.setVisibility(fleets ? View.VISIBLE : View.GONE);
        if (!fleets) {
            return;
        }
        if (!orderTapped) {
            order = wholeOrder(it[3]) ? it[3] : "";
        }
        showOrder();
    }

    /** A whole order is not touched by a fleet button (a stray tap would wipe it): 重选 first. */
    private void pickFleet(int fleet) {
        char d = (char) ('0' + fleet);
        if (order.length() < FLEETS && order.indexOf(d) < 0) {
            order += d;
            orderTapped = true;
        }
        showOrder();
    }

    private void showOrder() {
        StringBuilder t = new StringBuilder("舰队顺序：从大船到小船依次点 5 条船（大·中中·小小），要改先点「重选」\n");
        if (order.isEmpty()) {
            t.append("还没选");
        }
        for (int i = 0; i < order.length(); i++) {
            t.append(i == 0 ? "" : "  ").append(SIZES[i]).append(" 舰队").append(order.charAt(i) - '0' + 1);
        }
        if (order.length() == FLEETS) {
            t.append("  (").append(order).append(")");
        } else if (!order.isEmpty()) {
            t.append("  …还差 ").append(FLEETS - order.length()).append(" 条");
        }
        orderText.setText(t);
    }

    /** The entry is listed: not a dry run, or 显示试跑 is ticked, or it is the running script. */
    private boolean listed(String[] it) {
        return it[4].isEmpty() || showDry || it[0].equals(running);
    }

    /** The group has an entry to list. */
    private boolean hasListed(String group) {
        List<String[]> items = group == null ? null : groups.get(group);
        for (int j = 0; items != null && j < items.size(); j++) {
            if (listed(items.get(j))) {
                return true;
            }
        }
        return false;
    }

    /** The group holding script `id`, or null. */
    private String groupOf(String id) {
        for (Map.Entry<String, List<String[]>> e : groups.entrySet()) {
            for (String[] it : e.getValue()) {
                if (it[0].equals(id)) {
                    return e.getKey();
                }
            }
        }
        return null;
    }

    /** The group buttons (the shown one highlighted and scrolled into view) and its scripts: the
     *  one picked earlier checked, or else the running one. Dry runs only with 显示试跑 (the
     *  running script always); a dry run that was picked and is not shown any more is not picked. */
    private void render(String group) {
        if (!hasListed(group)) {            // (all of it dry runs, hidden: the first group with something)
            for (String g : groups.keySet()) {
                if (hasListed(g)) {
                    group = g;
                    break;
                }
            }
        }
        groupShown = group;
        groupRow.removeAllViews();
        Button shown = null;
        for (String g : groups.keySet()) {
            if (!hasListed(g)) {
                continue;
            }
            Button b = button(g, v -> {
                if (!g.equals(groupShown)) {
                    render(g);
                }
            });
            b.setAlpha(g.equals(groupShown) ? 1f : 0.55f);
            groupRow.addView(b);
            if (g.equals(groupShown)) {
                shown = b;
            }
        }
        group = groupShown;
        String[] picked = selected == null ? null : entry(selected);
        if (picked != null && !picked[4].isEmpty() && !showDry && !selected.equals(running)) {
            selected = null;
        }
        String check = selected != null && group != null && group.equals(groupOf(selected)) ? selected : running;
        rendering = true;
        list.removeAllViews();
        List<String[]> items = group == null ? null : groups.get(group);
        for (int j = 0; items != null && j < items.size(); j++) {
            if (!listed(items.get(j))) {
                continue;
            }
            RadioButton r = new RadioButton(this);
            r.setText(items.get(j)[1]);
            r.setTag(items.get(j)[0]);
            r.setTextColor(Color.WHITE);
            r.setTextSize(13);
            list.addView(r);
            if (items.get(j)[0].equals(check)) {
                r.setChecked(true);
            }
        }
        rendering = false;
        showInput();
        Button target = shown;
        if (target != null) {
            groupScroll.post(() -> groupScroll.smoothScrollTo(target.getLeft(), 0));
        }
    }

    private void refreshStatus() {
        if (!polling.compareAndSet(false, true)) {
            return;                         // the last poll has not answered yet
        }
        poller.execute(() -> {
            try {
                JSONObject st = new JSONObject(Api.get("/status"));
                String run = st.isNull("running") ? null : st.optString("running");
                double since = st.optDouble("since", 0);
                StringBuilder tail = new StringBuilder();
                JSONArray t = st.optJSONArray("tail");
                for (int i = 0; t != null && i < t.length(); i++) {
                    String line = t.optString(i);
                    tail.append(line.length() > 22 && line.startsWith("[") ? line.substring(12) : line).append('\n');
                }
                JSONObject slot = st.optJSONObject("slot");     // (a timed slot's tasks are running)
                String text = (run != null ? (st.optBoolean("stopping") ? "停止中（等手上这一步做完）: " : "运行中: ")
                        + st.optString("name") + (st.isNull("value") ? "" : " [" + st.optString("value") + "]") : "未运行"
                        + (st.isNull("last_exit") ? "" : " (上次退出 " + st.optInt("last_exit") + ")"))
                        + (slot == null ? "" : "\n定时 " + slot.optString("time") + "：第 " + slot.optInt("task") + "/"
                                + slot.optInt("of") + " 个任务" + (slot.isNull("back") ? "" : "，跑完回到之前的脚本"))
                        + "\n代码: " + st.optString("code")
                        + (st.isNull("updating") ? "" : "\n更新中：" + st.optString("updating"));
                onUi(() -> {
                    boolean changed = run == null ? running != null : !run.equals(running);
                    // (the first status only sets the baseline: the panel opened from the app icon
                    // while a script runs stays open)
                    boolean started = known && run != null && since != runningSince;
                    known = true;
                    running = run;
                    runningSince = run != null ? since : 0;
                    updateBubble();
                    if (started && panelShown) {
                        togglePanel();      // a script (re)started: out of the way of its taps
                    }
                    status.setText(text);
                    logView.setText(tail.toString().trim());
                    startSupervisor.setVisibility(View.GONE);
                    String code = st.optString("code");
                    boolean newCode = codeSeen != null && !code.equals(codeSeen);   // (an update)
                    codeSeen = code;
                    if (panelShown && (changed || newCode || !loaded)) {
                        jumpToRunning |= changed;
                        loadScripts();
                    }
                });
            } catch (Exception e) {
                onUi(() -> {
                    running = null;
                    updateBubble();
                    status.setText("服务未运行（手机重启过？）点“启动服务”");
                    logView.setText("");
                    startSupervisor.setVisibility(View.VISIBLE);
                });
            } finally {
                polling.set(false);
            }
        });
    }

    private void startSelected() {
        View v = list.findViewById(list.getCheckedRadioButtonId());
        if (v == null) {
            message.setText("先选一个脚本");
            return;
        }
        try {
            String id = (String) v.getTag(), path = "/start?id=" + Api.enc(id);
            String[] it = entry(id);
            if (it != null && "fleets".equals(it[2])) {
                if (order.length() != FLEETS) {
                    message.setText("先按从大船到小船的顺序点 5 条船");
                    return;
                }
                path += "&value=" + Api.enc(order);
                orderTapped = false;        // (sent: from here on the box follows what the supervisor kept)
            }
            action(path, 420000);           // (the old script's graceful stop + the game)
        } catch (Exception e) {
            message.setText("出错: " + e.getMessage());
        }
    }

    /** A request to the supervisor. 开始/停止/更新 close the panel at once: a stop or a restart
     *  may take minutes, in which the script must see the game; the answer comes as a toast. */
    private void action(String path, int timeoutMs) {
        message.setText("请稍候…");
        if (panelShown) {
            togglePanel();
        }
        boolean update = path.startsWith("/update");
        Toast.makeText(this, path.startsWith("/stop") ? "正在停止（等手上这一步做完）"
                : update ? "正在更新：从 GitHub 拉代码，可能要几分钟，结果会提示；进度在面板里看" : "正在启动",
                update ? Toast.LENGTH_LONG : Toast.LENGTH_SHORT).show();
        actions.execute(() -> {
            String msg;
            try {
                msg = new JSONObject(Api.post(path, timeoutMs)).optString("result");
            } catch (Exception e) {
                msg = "出错: " + e.getMessage();
            }
            String m = msg;
            onUi(() -> {
                message.setText(m);
                if (!panelShown) {
                    Toast.makeText(this, m, Toast.LENGTH_LONG).show();
                }
                loaded = false;             // (an update may have changed the list: read it on the next open)
                refreshStatus();
            });
        });
    }

    private void startSupervisor() {
        message.setText("正在启动服务…");
        actions.execute(() -> {
            String msg;
            try {
                msg = LocalAdb.shell(getFilesDir(), "127.0.0.1", 5555, START_SUPERVISOR, 60000).trim();
            } catch (Exception e) {
                msg = "启动失败: " + e + "（开发者选项里 USB 调试要开着）";
            }
            String m = msg;
            onUi(() -> {
                message.setText(m);
                ui.postDelayed(this::refreshStatus, 2500);
            });
        });
    }
}
