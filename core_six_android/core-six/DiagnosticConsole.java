package org.godotengine.editor;

import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import androidx.core.content.FileProvider;
import androidx.core.graphics.Insets;
import androidx.core.view.ViewCompat;
import androidx.core.view.WindowInsetsCompat;

import java.io.File;
import java.io.IOException;

/** In-editor diagnostic terminal with a minimize bubble and full-log export. */
public final class DiagnosticConsole {
    private final Activity activity;

    private FrameLayout overlay;
    private LinearLayout panel;
    private Button bubble;
    private FrameLayout.LayoutParams bubbleLayoutParams;
    private ScrollView scrollView;
    private TextView logView;
    private TextView statusView;
    private Button copyButton;
    private Button shareButton;
    private DiagnosticLogRecorder recorder;

    private boolean started;
    private boolean closed;
    private boolean actionRunning;
    private boolean bubbleMoved;
    private boolean touchDragged;
    private float touchDownX;
    private float touchDownY;
    private int touchStartLeft;
    private int touchStartTop;

    public DiagnosticConsole(Activity activity) {
        this.activity = activity;
    }

    /** Build the overlay and start recording. Safe to call from Activity.onCreate. */
    public void start() {
        if (started || closed) {
            return;
        }
        started = true;
        try {
            buildInterface();
            recorder = new DiagnosticLogRecorder(activity, new DiagnosticLogRecorder.Listener() {
                @Override
                public void onLines(String lines) {
                    appendLines(lines);
                }

                @Override
                public void onStatus(String message, boolean error) {
                    showStatus(message, error);
                }
            });
            recorder.start();
        } catch (RuntimeException error) {
            // Diagnostics must never prevent the editor itself from opening.
            close();
            Toast.makeText(activity, "Console de diagnóstico indisponível: " + error.getMessage(),
                    Toast.LENGTH_LONG).show();
        }
    }

    private void buildInterface() {
        ViewGroup decor = (ViewGroup) activity.getWindow().getDecorView();
        overlay = new FrameLayout(activity);
        overlay.setLayoutParams(new ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        overlay.setClickable(false);
        overlay.setFocusable(false);
        decor.addView(overlay);

        // Keep the terminal usable with edge-to-edge system bars without
        // requesting the dangerous SYSTEM_ALERT_WINDOW permission.
        ViewCompat.setOnApplyWindowInsetsListener(overlay, (view, windowInsets) -> {
            Insets insets = windowInsets.getInsets(WindowInsetsCompat.Type.systemBars());
            view.setPadding(insets.left, insets.top, insets.right, insets.bottom);
            if (!bubbleMoved && bubble != null && bubble.getVisibility() == View.VISIBLE) {
                positionBubbleAtBottom();
            }
            return windowInsets;
        });
        ViewCompat.requestApplyInsets(overlay);

        panel = new LinearLayout(activity);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setPadding(dp(12), dp(10), dp(12), dp(10));
        GradientDrawable panelBackground = new GradientDrawable();
        panelBackground.setColor(Color.argb(248, 18, 20, 25));
        panelBackground.setCornerRadius(dp(10));
        panel.setBackground(panelBackground);
        FrameLayout.LayoutParams panelParams = new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT);
        panelParams.setMargins(dp(8), dp(8), dp(8), dp(8));
        overlay.addView(panel, panelParams);

        LinearLayout header = new LinearLayout(activity);
        header.setOrientation(LinearLayout.HORIZONTAL);
        header.setGravity(Gravity.CENTER_VERTICAL);
        TextView title = new TextView(activity);
        title.setText("Console de diagnóstico");
        title.setTextColor(Color.WHITE);
        title.setTextSize(16);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        header.addView(title, new LinearLayout.LayoutParams(0,
                ViewGroup.LayoutParams.WRAP_CONTENT, 1));
        Button minimizeButton = makeButton("Minimizar");
        minimizeButton.setOnClickListener(view -> minimize());
        header.addView(minimizeButton, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        panel.addView(header, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        statusView = new TextView(activity);
        statusView.setText("Preparando gravação...");
        statusView.setTextColor(Color.LTGRAY);
        statusView.setTextSize(10);
        statusView.setPadding(0, dp(4), 0, dp(6));
        panel.addView(statusView, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        TextView scopeView = new TextView(activity);
        scopeView.setText("Escopo: logs do próprio app; logcat geral exige ADB, root ou Shizuku.");
        scopeView.setTextColor(Color.rgb(175, 185, 195));
        scopeView.setTextSize(9);
        scopeView.setPadding(0, 0, 0, dp(4));
        panel.addView(scopeView, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        scrollView = new ScrollView(activity);
        scrollView.setFillViewport(true);
        logView = new TextView(activity);
        logView.setText("Iniciando gravação...\n");
        logView.setTextColor(Color.rgb(225, 235, 240));
        logView.setTextSize(11);
        logView.setTypeface(Typeface.MONOSPACE);
        logView.setTextIsSelectable(true);
        logView.setPadding(dp(4), dp(4), dp(4), dp(4));
        scrollView.addView(logView, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        panel.addView(scrollView, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, 0, 1));

        LinearLayout actions = new LinearLayout(activity);
        actions.setOrientation(LinearLayout.HORIZONTAL);
        copyButton = makeButton("Copiar tudo");
        copyButton.setOnClickListener(view -> copyAll());
        actions.addView(copyButton, new LinearLayout.LayoutParams(0,
                ViewGroup.LayoutParams.WRAP_CONTENT, 1));
        shareButton = makeButton("Enviar arquivo");
        shareButton.setOnClickListener(view -> shareFile());
        actions.addView(shareButton, new LinearLayout.LayoutParams(0,
                ViewGroup.LayoutParams.WRAP_CONTENT, 1));
        panel.addView(actions, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        bubble = new Button(activity);
        bubble.setText("LOG");
        bubble.setTextColor(Color.WHITE);
        bubble.setTextSize(10);
        bubble.setTypeface(Typeface.DEFAULT_BOLD);
        bubble.setAllCaps(false);
        bubble.setMinWidth(0);
        bubble.setMinHeight(0);
        bubble.setPadding(0, 0, 0, 0);
        bubble.setContentDescription("Abrir console de diagnóstico");
        GradientDrawable bubbleBackground = new GradientDrawable();
        bubbleBackground.setColor(Color.rgb(35, 115, 190));
        bubbleBackground.setCornerRadius(dp(30));
        bubbleBackground.setStroke(dp(2), Color.WHITE);
        bubble.setBackground(bubbleBackground);
        bubbleLayoutParams = new FrameLayout.LayoutParams(dp(58), dp(58));
        bubbleLayoutParams.gravity = Gravity.TOP | Gravity.START;
        bubbleLayoutParams.leftMargin = dp(16);
        bubbleLayoutParams.topMargin = dp(16);
        overlay.addView(bubble, bubbleLayoutParams);
        bubble.setVisibility(View.GONE);
        bubble.setOnClickListener(view -> showPanel());
        bubble.setOnTouchListener(this::onBubbleTouch);

        overlay.post(() -> {
            if (!closed && !bubbleMoved) {
                positionBubbleAtBottom();
            }
        });
    }

    private Button makeButton(String text) {
        Button button = new Button(activity);
        button.setText(text);
        button.setTextSize(12);
        button.setAllCaps(false);
        button.setMinHeight(0);
        button.setMinimumHeight(0);
        button.setPadding(dp(8), dp(4), dp(8), dp(4));
        return button;
    }

    private void minimize() {
        if (closed || panel == null || bubble == null) {
            return;
        }
        panel.setVisibility(View.GONE);
        bubble.setVisibility(View.VISIBLE);
        if (!bubbleMoved) {
            positionBubbleAtBottom();
        }
        // Deliberately do not close or pause recorder: the bubble is only a
        // visibility change, so logcat and file writing continue.
    }

    private void showPanel() {
        if (closed || panel == null || bubble == null) {
            return;
        }
        bubble.setVisibility(View.GONE);
        panel.setVisibility(View.VISIBLE);
        scrollToBottom();
    }

    private void positionBubbleAtBottom() {
        if (overlay == null || bubble == null || bubbleLayoutParams == null) {
            return;
        }
        int size = dp(58);
        int right = dp(16);
        int bottom = dp(16);
        int horizontalInsets = overlay.getPaddingLeft() + overlay.getPaddingRight();
        int verticalInsets = overlay.getPaddingTop() + overlay.getPaddingBottom();
        bubbleLayoutParams.leftMargin = Math.max(0, overlay.getWidth() - horizontalInsets - size - right);
        bubbleLayoutParams.topMargin = Math.max(0, overlay.getHeight() - verticalInsets - size - bottom);
        bubble.setLayoutParams(bubbleLayoutParams);
    }

    private boolean onBubbleTouch(View view, MotionEvent event) {
        switch (event.getActionMasked()) {
            case MotionEvent.ACTION_DOWN:
                touchDownX = event.getRawX();
                touchDownY = event.getRawY();
                touchStartLeft = bubbleLayoutParams.leftMargin;
                touchStartTop = bubbleLayoutParams.topMargin;
                touchDragged = false;
                return true;
            case MotionEvent.ACTION_MOVE:
                float distanceX = event.getRawX() - touchDownX;
                float distanceY = event.getRawY() - touchDownY;
                if (!touchDragged && Math.hypot(distanceX, distanceY) > dp(8)) {
                    touchDragged = true;
                    bubbleMoved = true;
                }
                if (touchDragged) {
                    int horizontalInsets = overlay.getPaddingLeft() + overlay.getPaddingRight();
                    int verticalInsets = overlay.getPaddingTop() + overlay.getPaddingBottom();
                    int maxLeft = Math.max(0, overlay.getWidth() - horizontalInsets - bubble.getWidth());
                    int maxTop = Math.max(0, overlay.getHeight() - verticalInsets - bubble.getHeight());
                    bubbleLayoutParams.leftMargin = clamp(
                            touchStartLeft + Math.round(distanceX), 0, maxLeft);
                    bubbleLayoutParams.topMargin = clamp(
                            touchStartTop + Math.round(distanceY), 0, maxTop);
                    bubble.setLayoutParams(bubbleLayoutParams);
                }
                return true;
            case MotionEvent.ACTION_UP:
                if (!touchDragged) {
                    bubble.performClick();
                }
                return true;
            case MotionEvent.ACTION_CANCEL:
                return true;
            default:
                return false;
        }
    }

    private void appendLines(String lines) {
        if (closed || logView == null || scrollView == null) {
            return;
        }
        boolean followOutput = isAtBottom();
        logView.append(lines);
        if (followOutput) {
            scrollToBottom();
        }
    }

    private boolean isAtBottom() {
        if (scrollView.getChildCount() == 0) {
            return true;
        }
        View child = scrollView.getChildAt(0);
        return scrollView.getScrollY() + scrollView.getHeight() >= child.getHeight() - dp(24);
    }

    private void scrollToBottom() {
        if (scrollView == null) {
            return;
        }
        scrollView.post(() -> {
            if (!closed && scrollView != null) {
                scrollView.fullScroll(View.FOCUS_DOWN);
            }
        });
    }

    private void showStatus(String message, boolean error) {
        if (closed || statusView == null) {
            return;
        }
        statusView.setText(message);
        statusView.setTextColor(error ? Color.rgb(255, 135, 135) : Color.LTGRAY);
    }

    private void copyAll() {
        if (closed || recorder == null || actionRunning) {
            return;
        }
        actionRunning = true;
        setActionsEnabled(false);
        new Thread(() -> {
            final String contents;
            try {
                contents = recorder.readAll();
            } catch (IOException error) {
                activity.runOnUiThread(() -> copyFailed(error.getMessage()));
                return;
            }
            activity.runOnUiThread(() -> {
                if (closed) {
                    return;
                }
                ClipboardManager clipboard = (ClipboardManager)
                        activity.getSystemService(Context.CLIPBOARD_SERVICE);
                if (clipboard == null) {
                    copyFailed("Clipboard indisponível");
                    return;
                }
                clipboard.setPrimaryClip(ClipData.newPlainText("CoreSix console", contents));
                actionRunning = false;
                setActionsEnabled(true);
                showStatus("Console completo copiado (" + contents.length() + " caracteres).", false);
                Toast.makeText(activity, "Console completo copiado", Toast.LENGTH_SHORT).show();
            });
        }, "CoreSix-copy-console").start();
    }

    private void copyFailed(String message) {
        if (closed) {
            return;
        }
        actionRunning = false;
        setActionsEnabled(true);
        showStatus("Não foi possível copiar o console: " + message, true);
    }

    private void shareFile() {
        if (closed || recorder == null || recorder.getLogFile() == null) {
            return;
        }
        try {
            recorder.flush();
            File file = recorder.getLogFile();
            Uri uri = FileProvider.getUriForFile(activity,
                    activity.getPackageName() + ".fileprovider", file);
            Intent send = new Intent(Intent.ACTION_SEND);
            send.setType("text/plain");
            send.putExtra(Intent.EXTRA_STREAM, uri);
            send.putExtra(Intent.EXTRA_SUBJECT, "CoreSix - console de diagnóstico");
            send.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
            activity.startActivity(Intent.createChooser(send, "Enviar arquivo completo"));
            showStatus("Arquivo completo pronto para compartilhamento: " + file.getName(), false);
        } catch (IOException | RuntimeException error) {
            showStatus("Não foi possível compartilhar o arquivo: " + error.getMessage(), true);
        }
    }

    private void setActionsEnabled(boolean enabled) {
        if (copyButton != null) {
            copyButton.setEnabled(enabled);
        }
        if (shareButton != null) {
            shareButton.setEnabled(enabled);
        }
    }

    /** Called from Activity.onDestroy; minimization never calls this method. */
    public void close() {
        if (closed) {
            return;
        }
        closed = true;
        if (recorder != null) {
            recorder.close();
        }
        if (overlay != null && overlay.getParent() instanceof ViewGroup) {
            ((ViewGroup) overlay.getParent()).removeView(overlay);
        }
    }

    private int dp(int value) {
        return Math.round(value * activity.getResources().getDisplayMetrics().density);
    }

    private static int clamp(int value, int minimum, int maximum) {
        return Math.max(minimum, Math.min(value, maximum));
    }
}
