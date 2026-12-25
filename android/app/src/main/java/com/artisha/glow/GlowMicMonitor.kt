package com.artisha.glow

import android.annotation.SuppressLint
import android.media.AudioAttributes
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.AudioTrack
import android.media.MediaRecorder
import android.os.SystemClock
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.launch
import kotlin.math.log10
import kotlin.math.max
import kotlin.math.sqrt

data class MicReading(
    val db: Float = -120f,
    val level: Int = 0,
    val peak: Int = 0,
    val peakDb: Float = -120f,
    val voice: Boolean = false,
)

data class MicUiState(
    val running: Boolean = false,
    val listening: Boolean = false,
    val threshold: Int = 55,
    val reading: MicReading = MicReading(),
    val error: String? = null,
)

/**
 * Локальный метр голоса с микрофона телефона. Это НЕ микрофон гирлянды:
 * контроллеры не отдают аудио. PCM обрабатывается в памяти и не записывается.
 */
class GlowMicMonitor(private val onState: (MicUiState) -> Unit) {
    private val lock = Any()
    private var current = MicUiState()
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Default)

    @Volatile private var running = false
    @Volatile private var listening = false
    private var record: AudioRecord? = null
    private var track: AudioTrack? = null
    private var job: Job? = null
    private var smoothedDb = -120f
    private var peakDb = -120f
    private var lastPeakAt = 0L
    private var lastVoiceAt = 0L

    private fun setState(transform: (MicUiState) -> MicUiState) {
        val next = synchronized(lock) {
            current = transform(current)
            current
        }
        onState(next)
    }

    fun setThreshold(percent: Int) {
        val v = percent.coerceIn(0, 100)
        setState { it.copy(threshold = v) }
    }

    fun thresholdDb(percent: Int = current.threshold): Float = -15f - (percent.coerceIn(0, 100) / 100f) * 45f

    @SuppressLint("MissingPermission")
    fun start(): Boolean {
        if (running) return true
        val minBuffer = try {
            AudioRecord.getMinBufferSize(SAMPLE_RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT)
        } catch (_: Exception) { AudioRecord.ERROR }
        if (minBuffer <= 0) {
            setState { it.copy(error = "Микрофон телефона недоступен (ошибка инициализации).") }
            return false
        }
        val rec = try {
            AudioRecord.Builder()
                .setAudioSource(MediaRecorder.AudioSource.MIC)
                .setAudioFormat(
                    AudioFormat.Builder()
                        .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                        .setSampleRate(SAMPLE_RATE)
                        .setChannelMask(AudioFormat.CHANNEL_IN_MONO)
                        .build()
                )
                .setBufferSizeInBytes(maxOf(minBuffer, 8192))
                .build()
        } catch (e: SecurityException) {
            setState { it.copy(error = "Нет разрешения на микрофон. Разрешите доступ к микрофону в настройках Android.") }
            return false
        } catch (e: Exception) {
            setState { it.copy(error = "Не удалось открыть микрофон: ${e.message ?: "ошибка"}") }
            return false
        }
        if (rec.state != AudioRecord.STATE_INITIALIZED) {
            try { rec.release() } catch (_: Exception) { }
            setState { it.copy(error = "Микрофон не инициализирован. Проверьте, не занят ли он другим приложением.") }
            return false
        }
        try {
            rec.startRecording()
        } catch (e: Exception) {
            try { rec.release() } catch (_: Exception) { }
            setState { it.copy(error = "Не удалось начать запись с микрофона: ${e.message ?: "ошибка"}") }
            return false
        }
        record = rec
        running = true
        listening = false
        smoothedDb = -120f
        peakDb = -120f
        lastVoiceAt = 0L
        lastPeakAt = 0L
        setState { it.copy(running = true, listening = false, reading = MicReading(), error = null) }
        job = scope.launch { readLoop(rec) }
        return true
    }

    @SuppressLint("MissingPermission")
    private fun readLoop(rec: AudioRecord) {
        val buf = ShortArray(1024)
        while (running) {
            val n = try { rec.read(buf, 0, buf.size) } catch (_: Exception) { -1 }
            if (!running) break
            if (n <= 0) {
                if (n < 0) {
                    running = false
                    setState { it.copy(running = false, listening = false, error = "Ошибка чтения с микрофона.") }
                }
                continue
            }
            val rawDb = pcm16Db(buf, n)
            if (rawDb > smoothedDb) smoothedDb += (rawDb - smoothedDb) * 0.62f
            else smoothedDb += (rawDb - smoothedDb) * 0.22f
            if (smoothedDb < -110f) smoothedDb = rawDb
            if (smoothedDb < -120f) smoothedDb = -120f
            val now = SystemClock.elapsedRealtime()
            if (rawDb >= peakDb || now - lastPeakAt > 800L) {
                peakDb = rawDb
                lastPeakAt = now
            } else {
                peakDb = max(rawDb, peakDb - 0.9f)
            }
            val th = synchronized(lock) { current.threshold }
            if (rawDb >= thresholdDb(th)) lastVoiceAt = now
            val voice = now < lastVoiceAt + 450L
            val reading = MicReading(
                db = smoothedDb,
                level = levelPercent(smoothedDb).toInt().coerceIn(0, 100),
                peak = levelPercent(peakDb).toInt().coerceIn(0, 100),
                peakDb = peakDb,
                voice = voice,
            )
            setState { it.copy(reading = reading) }
            if (listening) {
                val output = track
                if (output != null) {
                    try { output.write(buf, 0, n) } catch (_: Exception) { }
                }
            }
        }
    }

    private fun createTrack(): AudioTrack {
        val min = AudioTrack.getMinBufferSize(SAMPLE_RATE, AudioFormat.CHANNEL_OUT_MONO, AudioFormat.ENCODING_PCM_16BIT)
        val size = maxOf(if (min > 0) min else 4096, 8192)
        return AudioTrack.Builder()
            .setAudioAttributes(
                AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_MEDIA)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                    .build()
            )
            .setAudioFormat(
                AudioFormat.Builder()
                    .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                    .setSampleRate(SAMPLE_RATE)
                    .setChannelMask(AudioFormat.CHANNEL_OUT_MONO)
                    .build()
            )
            .setBufferSizeInBytes(size)
            .setTransferMode(AudioTrack.MODE_STREAM)
            .build()
    }

    /** Включить/выключить прослушивание микрофона через динамик телефона. */
    fun setListening(enabled: Boolean): Boolean {
        if (!running) {
            if (enabled) setState { it.copy(error = "Сначала включите микрофон.") }
            return false
        }
        if (enabled == listening) return true
        if (enabled) {
            val newTrack = try {
                createTrack().also { it.play() }
            } catch (e: Exception) {
                setState { it.copy(error = "Не удалось открыть динамик: ${e.message ?: "ошибка"}") }
                return false
            }
            track = newTrack
            listening = true
            setState { it.copy(listening = true, error = null) }
            return true
        } else {
            listening = false
            val old = track
            track = null
            try { old?.stop() } catch (_: Exception) { }
            try { old?.release() } catch (_: Exception) { }
            setState { it.copy(listening = false) }
            return true
        }
    }

    /** Остановить захват и вернуть индикаторы в исходное состояние. */
    fun stop() {
        if (!running && job == null) return
        running = false
        listening = false
        val rec = record
        record = null
        try { rec?.stop() } catch (_: Exception) { }
        val j = job
        job = null
        j?.cancel()
        if (rec != null) {
            j?.invokeOnCompletion { try { rec.release() } catch (_: Exception) { } }
        }
        val old = track
        track = null
        try { old?.stop() } catch (_: Exception) { }
        try { old?.release() } catch (_: Exception) { }
        setState { MicUiState(threshold = it.threshold) }
    }

    fun clearError() {
        setState { it.copy(error = null) }
    }

    fun dispose() {
        stop()
        scope.cancel()
    }

    companion object {
        const val SAMPLE_RATE = 44100
    }
}

/** RMS-уровень PCM16 mono в dBFS. Тишина ограничена снизу −120 dBFS. */
fun pcm16Db(samples: ShortArray, count: Int = samples.size): Float {
    val n = minOf(count, samples.size)
    if (n <= 0) return -120f
    var sum = 0.0
    for (i in 0 until n) {
        val v = samples[i].toDouble()
        sum += v * v
    }
    val rms = sqrt(sum / n) / 32768.0
    return max(-120.0, 20.0 * log10(max(rms, 1e-7))).toFloat()
}

/** Шкала 0–100 %: −60 dBFS → 0 %, 0 dBFS → 100 %. */
fun levelPercent(db: Float): Float = ((db + 60f) / 60f * 100f).coerceIn(0f, 100f)
