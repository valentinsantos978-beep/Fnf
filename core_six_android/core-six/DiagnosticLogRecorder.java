package org.godotengine.editor;

import android.content.Context;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.os.Process;

import java.io.BufferedReader;
import java.io.BufferedWriter;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStreamWriter;
import java.nio.charset.StandardCharsets;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.Queue;
import java.util.concurrent.ConcurrentLinkedQueue;
import java.util.concurrent.atomic.AtomicBoolean;

/**
 * Continuously records logcat entries belonging to this editor process.
 *
 * <p>An ordinary Android app cannot read other apps' logcat entries. Android
 * restricts this unprivileged reader to its own UID, which includes all of this
 * app's editor processes without READ_LOGS, root, ADB, or Shizuku. The recorder
 * deliberately has no activity lifecycle dependency: hiding the console UI does
 * not stop this thread or the logcat process.</p>
 */
final class DiagnosticLogRecorder {
    interface Listener {
        void onLines(String lines);

        void onStatus(String message, boolean error);
    }

    private static final int UI_BATCH_LINES = 300;
    private static final long UI_BATCH_DELAY_MS = 100;

    private final Context context;
    private final Handler mainHandler;
    private final Listener listener;
    private final Object fileLock = new Object();
    private final Queue<String> pendingLines = new ConcurrentLinkedQueue<>();
    private final AtomicBoolean uiFlushScheduled = new AtomicBoolean(false);

    private File logFile;
    private BufferedWriter writer;
    private Process logcatProcess;
    private Thread readerThread;
    private volatile boolean running;
    private volatile boolean closed;

    private final Runnable uiDrain = new Runnable() {
        @Override
        public void run() {
            uiFlushScheduled.set(false);
            if (closed) {
                return;
            }
            StringBuilder batch = new StringBuilder();
            String line;
            int count = 0;
            while (count < UI_BATCH_LINES && (line = pendingLines.poll()) != null) {
                batch.append(line).append('\n');
                count++;
            }
            if (batch.length() > 0) {
                listener.onLines(batch.toString());
            }
            if (!pendingLines.isEmpty()) {
                scheduleUiFlush();
            }
        }
    };

    DiagnosticLogRecorder(Context context, Listener listener) {
        this.context = context.getApplicationContext();
        this.mainHandler = new Handler(Looper.getMainLooper());
        this.listener = listener;
    }

    File getLogFile() {
        return logFile;
    }

    boolean isRunning() {
        return running;
    }

    void start() {
        if (running) {
            return;
        }
        closed = false;

        File directory = new File(context.getFilesDir(), "diagnostics");
        if (!directory.isDirectory() && !directory.mkdirs() && !directory.isDirectory()) {
            postStatus("Não foi possível criar a pasta de diagnóstico: " + directory, true);
            return;
        }

        // Keep one append-only file across editor restarts. This makes "copy
        // all" and "share file" refer to the same complete diagnostic stream.
        logFile = new File(directory, "editor-console.log");
        try {
            synchronized (fileLock) {
                writer = new BufferedWriter(new OutputStreamWriter(
                        new FileOutputStream(logFile, true), StandardCharsets.UTF_8));
                writeSessionHeaderLocked();
                writer.flush();
            }
        } catch (IOException error) {
            postStatus("Não foi possível abrir o arquivo de diagnóstico: " + error.getMessage(), true);
            closeWriterLocked();
            return;
        }

        pendingLines.clear();
        running = true;
        try {
            // Do not request READ_LOGS. On Android 4.1+ an unprivileged logcat
            // reader is restricted to its own UID, so this includes all editor
            // processes of this app, not just the activity's current PID.
            // The *:V filterspec retains every available priority level.
            logcatProcess = new ProcessBuilder("logcat", "-v", "threadtime", "*:V")
                    .redirectErrorStream(true)
                    .start();
        } catch (IOException error) {
            running = false;
            writeLocalLine("Não foi possível iniciar o logcat: " + error.getMessage());
            postStatus("Falha ao iniciar o logcat: " + error.getMessage(), true);
            closeWriterLocked();
            return;
        }

        final Process process = logcatProcess;
        readerThread = new Thread(() -> readLogcat(process), "CoreSix-diagnostic-logcat");
        readerThread.setDaemon(true);
        readerThread.start();
        postStatus("Gravando logs acessíveis do editor em " + logFile.getAbsolutePath(), false);
    }

    private void readLogcat(Process process) {
        String terminationError = null;
        try (BufferedReader reader = new BufferedReader(new InputStreamReader(
                process.getInputStream(), StandardCharsets.UTF_8))) {
            String line;
            while (running && (line = reader.readLine()) != null) {
                writeLine(line);
            }
        } catch (IOException error) {
            if (running) {
                terminationError = error.getMessage();
            }
        } finally {
            flushWriter();
            if (running) {
                running = false;
                String suffix = terminationError == null ? "" : ": " + terminationError;
                postStatus("A gravação do logcat terminou" + suffix, true);
            }
            scheduleUiFlush();
        }
    }

    private void writeLine(String line) {
        synchronized (fileLock) {
            if (!running || writer == null) {
                return;
            }
            try {
                writer.write(line);
                writer.newLine();
                // Flush each entry so copying/sharing never depends on a
                // buffered writer being closed first.
                writer.flush();
            } catch (IOException error) {
                running = false;
                postStatus("Falha ao gravar o console: " + error.getMessage(), true);
                return;
            }
        }
        pendingLines.offer(line);
        scheduleUiFlush();
    }

    private void writeLocalLine(String line) {
        synchronized (fileLock) {
            if (writer == null) {
                return;
            }
            try {
                writer.write(line);
                writer.newLine();
                writer.flush();
            } catch (IOException ignored) {
                // The status callback below still reports the original error.
            }
        }
    }

    private void writeSessionHeaderLocked() throws IOException {
        String timestamp = new SimpleDateFormat("yyyy-MM-dd HH:mm:ss Z", Locale.US).format(new Date());
        writer.write("\n===== CoreSix diagnostic session =====");
        writer.newLine();
        writer.write("Started: " + timestamp);
        writer.newLine();
        writer.write("Device: " + Build.MANUFACTURER + " " + Build.MODEL);
        writer.newLine();
        writer.write("Android: " + Build.VERSION.RELEASE + " (SDK " + Build.VERSION.SDK_INT + ")");
        writer.newLine();
        writer.write("Package: " + context.getPackageName() + "; PID: " + Process.myPid());
        writer.newLine();
        writer.write("Scope: logcat accessible to this app UID; no other apps' logs are requested.");
        writer.newLine();
        writer.write("======================================");
        writer.newLine();
    }

    private void scheduleUiFlush() {
        if (closed) {
            return;
        }
        if (uiFlushScheduled.compareAndSet(false, true)) {
            mainHandler.postDelayed(uiDrain, UI_BATCH_DELAY_MS);
        }
    }

    private void postStatus(String message, boolean error) {
        if (closed) {
            return;
        }
        mainHandler.post(() -> {
            if (!closed) {
                listener.onStatus(message, error);
            }
        });
    }

    /** Flush pending file output before a snapshot or a FileProvider share. */
    void flush() throws IOException {
        synchronized (fileLock) {
            if (writer != null) {
                writer.flush();
            }
        }
    }

    /** Return the complete file, including entries not yet drawn by the UI. */
    String readAll() throws IOException {
        synchronized (fileLock) {
            if (writer != null) {
                writer.flush();
            }
            if (logFile == null) {
                throw new IOException("Diagnostic file is not available");
            }
            try (InputStream input = new FileInputStream(logFile);
                    ByteArrayOutputStream output = new ByteArrayOutputStream()) {
                byte[] buffer = new byte[16 * 1024];
                int count;
                while ((count = input.read(buffer)) != -1) {
                    output.write(buffer, 0, count);
                }
                return new String(output.toByteArray(), StandardCharsets.UTF_8);
            }
        }
    }

    void close() {
        closed = true;
        running = false;
        if (logcatProcess != null) {
            logcatProcess.destroy();
            logcatProcess = null;
        }
        if (readerThread != null) {
            readerThread.interrupt();
            readerThread = null;
        }
        mainHandler.removeCallbacks(uiDrain);
        uiFlushScheduled.set(false);
        pendingLines.clear();
        closeWriterLocked();
    }

    private void flushWriter() {
        synchronized (fileLock) {
            if (writer != null) {
                try {
                    writer.flush();
                } catch (IOException ignored) {
                    // close() still closes the stream and reports no UI error
                    // after the activity has been destroyed.
                }
            }
        }
    }

    private void closeWriterLocked() {
        synchronized (fileLock) {
            if (writer != null) {
                try {
                    writer.flush();
                    writer.close();
                } catch (IOException ignored) {
                    // Best effort during activity teardown.
                }
                writer = null;
            }
        }
    }
}
