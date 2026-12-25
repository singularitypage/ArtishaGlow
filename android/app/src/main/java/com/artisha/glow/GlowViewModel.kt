package com.artisha.glow

import android.app.Application
import android.graphics.Color
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class TimerUi(
    val endsAt: Long,
    val totalSeconds: Int,
    val remainingSeconds: Int,
    val turnOn: Boolean,
    val roles: List<GlowRole>,
)

data class GlowUiState(
    val devices: Map<GlowRole, DeviceConnection> = GlowRole.entries.associateWith { DeviceConnection(it) },
    val target: GlowTarget = GlowTarget.BOTH,
    val colors: Map<GlowRole, String> = GlowRole.entries.associateWith { it.defaultColor },
    val brightness: Map<GlowRole, Int> = mapOf(GlowRole.STRIP to 62, GlowRole.GARLAND to 75),
    val speed: Map<GlowRole, Int> = mapOf(GlowRole.STRIP to 50, GlowRole.GARLAND to 55),
    val power: Map<GlowRole, Boolean> = mapOf(GlowRole.STRIP to false, GlowRole.GARLAND to false),
    val boost: Boolean = false,
    val dialect: BrightnessDialect = BrightnessDialect.AUTO,
    val effectRole: GlowRole = GlowRole.GARLAND,
    val activeEffect: Map<GlowRole, String?> = mapOf(GlowRole.STRIP to null, GlowRole.GARLAND to null),
    val micSensitivity: Int = DEFAULT_MIC_SENSITIVITY,
    val timer: TimerUi? = null,
    val toast: String? = null,
) {
    fun device(role: GlowRole): DeviceConnection = devices[role] ?: DeviceConnection(role)
    fun color(role: GlowRole): String = colors[role] ?: role.defaultColor
    fun brightnessOf(role: GlowRole): Int = brightness[role] ?: 50
    fun speedOf(role: GlowRole): Int = speed[role] ?: 50
    fun isPower(role: GlowRole): Boolean = power[role] ?: false
}

class GlowViewModel(application: Application) : AndroidViewModel(application) {
    private val prefs = application.getSharedPreferences("artisha_glow", Application.MODE_PRIVATE)
    val catalog: GlowCatalog = GlowCatalog.fromJson(
        application.assets.open("garland_patterns.json").bufferedReader().use { it.readText() }
    )

    val ble = GlowBleManager(application)

    private val _state = MutableStateFlow(restoreState(GlowUiState(devices = ble.devices.value)))
    val state: StateFlow<GlowUiState> = _state

    private val _micState = MutableStateFlow(MicUiState())
    val micState: StateFlow<MicUiState> = _micState

    private val micMonitor = GlowMicMonitor { _micState.value = it }
    private var timerJob: Job? = null

    init {
        viewModelScope.launch {
            ble.devices.collect { devices ->
                _state.update { it.copy(devices = devices) }
            }
        }
        val savedThreshold = prefs.getInt("mic_threshold", 55).coerceIn(0, 100)
        _micState.value = _micState.value.copy(threshold = savedThreshold)
        micMonitor.setThreshold(savedThreshold)
    }

    // --------------------------------------------------------------- persistence
    private fun restoreState(base: GlowUiState): GlowUiState {
        val target = GlowTarget.fromKey(prefs.getString("target", base.target.key) ?: "both")
        val dialect = BrightnessDialect.fromKey(prefs.getString("dialect", "auto") ?: "auto")
        val effectRole = GlowRole.fromKey(prefs.getString("effect_role", "garland") ?: "garland") ?: GlowRole.GARLAND
        val colors = GlowRole.entries.associateWith { role ->
            val value = prefs.getString("color_" + role.key, role.defaultColor) ?: role.defaultColor
            if (Regex("^#[0-9A-Fa-f]{6}$").matches(value)) value.uppercase() else role.defaultColor
        }
        val brightness = GlowRole.entries.associateWith { role -> prefs.getInt("brightness_" + role.key, base.brightnessOf(role)) }
        val speed = GlowRole.entries.associateWith { role -> prefs.getInt("speed_" + role.key, base.speedOf(role)).coerceIn(0, 100) }
        val power = GlowRole.entries.associateWith { role -> prefs.getBoolean("power_" + role.key, false) }
        val active = GlowRole.entries.associateWith { role -> prefs.getString("active_" + role.key, null) }
        return base.copy(
            target = target,
            dialect = dialect,
            effectRole = effectRole,
            colors = colors,
            brightness = brightness,
            speed = speed,
            power = power,
            boost = prefs.getBoolean("boost", false),
            activeEffect = active,
            micSensitivity = prefs.getInt("mic_sensitivity", DEFAULT_MIC_SENSITIVITY).coerceIn(0, 100),
        )
    }

    private fun persist() {
        val s = _state.value
        val e = prefs.edit()
            .putString("target", s.target.key)
            .putString("dialect", s.dialect.key)
            .putString("effect_role", s.effectRole.key)
            .putBoolean("boost", s.boost)
            .putInt("mic_sensitivity", s.micSensitivity)
        for (role in GlowRole.entries) {
            e.putString("color_" + role.key, s.color(role))
            e.putInt("brightness_" + role.key, s.brightnessOf(role))
            e.putInt("speed_" + role.key, s.speedOf(role))
            e.putBoolean("power_" + role.key, s.isPower(role))
            e.putString("active_" + role.key, s.activeEffect[role])
        }
        e.apply()
    }

    // --------------------------------------------------------------------- toast
    private fun showToast(message: String) {
        _state.update { it.copy(toast = message) }
    }

    fun notify(message: String) = showToast(message)

    fun clearToast() {
        _state.update { if (it.toast == null) it else it.copy(toast = null) }
    }

    // -------------------------------------------------------------------- connect
    fun scanNow() {
        if (!ble.isSupported()) {
            showToast("Bluetooth LE не поддерживается на этом смартфоне.")
            return
        }
        if (!ble.isBluetoothEnabled()) {
            showToast("Bluetooth выключен — включите его и повторите поиск.")
            return
        }
        if (!ble.startScan()) showToast("Не удалось начать поиск Bluetooth-устройств.")
    }

    // ------------------------------------------------------------------- control
    fun setTarget(target: GlowTarget) {
        if (_state.value.target == target) return
        _state.update { it.copy(target = target) }
        persist()
    }

    fun setEffectRole(role: GlowRole) {
        if (_state.value.effectRole == role) return
        _state.update { it.copy(effectRole = role) }
        persist()
    }

    private fun connected(roles: List<GlowRole>): List<GlowRole> = roles.filter { ble.devices.value.getValue(it).isConnected }

    fun togglePower() {
        val st = _state.value
        val roles = connected(st.target.roles)
        if (roles.isEmpty()) {
            showToast("Нет подключения. Сначала найдите и подключите устройство.")
            return
        }
        val turnOn = !roles.all { st.isPower(it) }
        for (role in roles) {
            if (ble.send(role, listOf(powerFrame(turnOn)))) {
                _state.update { it.copy(power = it.power + (role to turnOn)) }
            }
        }
        persist()
    }

    private fun setPowerFor(roles: List<GlowRole>, turnOn: Boolean): Boolean {
        val conn = connected(roles)
        if (conn.isEmpty()) return false
        for (role in conn) {
            if (ble.send(role, listOf(powerFrame(turnOn)))) {
                _state.update { it.copy(power = it.power + (role to turnOn)) }
            }
        }
        persist()
        return true
    }

    fun setColor(hex: String) {
        if (!Regex("^#[0-9A-Fa-f]{6}$").matches(hex)) return
        val hexColor = hex.uppercase()
        val color = try { Color.parseColor(hexColor) } catch (_: Exception) { return }
        val st = _state.value
        val roles = connected(st.target.roles)
        if (roles.isEmpty()) {
            showToast("Нет подключения. Сначала найдите и подключите устройство.")
            return
        }
        val r = Color.red(color)
        val g = Color.green(color)
        val b = Color.blue(color)
        for (role in roles) {
            val frames = ArrayList<ByteArray>()
            if (!st.isPower(role)) frames.add(powerFrame(true))
            frames.add(colorFrame(r, g, b))
            if (ble.send(role, frames)) {
                _state.update {
                    it.copy(
                        colors = it.colors + (role to hexColor),
                        power = it.power + (role to true),
                        activeEffect = it.activeEffect + (role to null),
                    )
                }
            }
        }
        persist()
    }

    fun setBrightness(value: Int) {
        val st = _state.value
        val roles = connected(st.target.roles)
        if (roles.isEmpty()) {
            showToast("Нет подключения. Сначала найдите и подключите устройство.")
            return
        }
        for (role in roles) {
            val level = if (role == GlowRole.STRIP) clamp(value, 0, BRIGHTNESS_MAX)
            else clamp(value, 0, if (st.boost) BOOST_MAX else BRIGHTNESS_MAX)
            if (ble.send(role, brightnessFrames(role, level, st.dialect))) {
                _state.update { it.copy(brightness = it.brightness + (role to level)) }
            }
        }
        persist()
    }

    fun setSpeed(value: Int, role: GlowRole? = null) {
        val st = _state.value
        val roles = if (role != null) listOf(role) else st.target.roles
        val conn = connected(roles)
        val level = clamp(value, 0, 100)
        for (r in conn) {
            if (ble.send(r, listOf(speedFrame(level)))) {
                _state.update { it.copy(speed = it.speed + (r to level)) }
            }
        }
        if (role == null && conn.isEmpty()) showToast("Нет подключения. Скорость не отправлена.")
        persist()
    }

    fun setBoost(enabled: Boolean) {
        val st = _state.value
        if (GlowRole.GARLAND !in st.target.roles) return
        if (!st.device(GlowRole.GARLAND).isConnected) {
            showToast("Гирлянда не в сети — Boost сейчас недоступен.")
            return
        }
        var b = st.brightnessOf(GlowRole.GARLAND)
        if (enabled && b <= BRIGHTNESS_MAX) b = DEFAULT_BOOST_LEVEL
        if (!enabled) b = minOf(b, BRIGHTNESS_MAX)
        _state.update { it.copy(boost = enabled, brightness = it.brightness + (GlowRole.GARLAND to b)) }
        ble.send(GlowRole.GARLAND, brightnessFrames(GlowRole.GARLAND, b, st.dialect))
        persist()
    }

    fun setDialect(dialect: BrightnessDialect) {
        _state.update { it.copy(dialect = dialect) }
        persist()
    }

    fun applyScene(scene: GlowScene) {
        val st = _state.value
        val roles = connected(st.target.roles)
        if (roles.isEmpty()) {
            showToast("Нет подключения. Сначала найдите и подключите устройство.")
            return
        }
        val color = try { Color.parseColor(scene.color) } catch (_: Exception) { return }
        for (role in roles) {
            val frames = ArrayList<ByteArray>()
            if (!st.isPower(role)) frames.add(powerFrame(true))
            val level = minOf(scene.brightness, BRIGHTNESS_MAX)
            frames.addAll(brightnessFrames(role, level, st.dialect))
            frames.add(colorFrame(Color.red(color), Color.green(color), Color.blue(color)))
            if (ble.send(role, frames)) {
                _state.update {
                    it.copy(
                        colors = it.colors + (role to scene.color),
                        brightness = it.brightness + (role to level),
                        power = it.power + (role to true),
                        activeEffect = it.activeEffect + (role to null),
                        boost = if (role == GlowRole.GARLAND) false else it.boost,
                    )
                }
            }
        }
        persist()
    }

    fun chooseEffect(effect: GlowEffect) {
        val st = _state.value
        val role = st.effectRole
        if (effect.kind != "classic" && role != GlowRole.GARLAND) return
        if (!st.device(role).isConnected) {
            showToast(if (role == GlowRole.GARLAND) "Гирлянда не в сети — эффект не отправлен." else "Лента не в сети — эффект не отправлен.")
            return
        }
        val frames = ArrayList<ByteArray>()
        if (!st.isPower(role)) frames.add(powerFrame(true))
        frames.addAll(effectFrames(role, effect.kind, effect.id, st.speedOf(role)))
        if (ble.send(role, frames)) {
            _state.update {
                it.copy(
                    power = it.power + (role to true),
                    activeEffect = it.activeEffect + (role to effect.key),
                )
            }
            persist()
        }
    }

    fun setMicSensitivity(value: Int) {
        val level = clamp(value, 0, 100)
        _state.update { it.copy(micSensitivity = level) }
        val st = _state.value
        if (st.device(GlowRole.GARLAND).isConnected) ble.send(GlowRole.GARLAND, listOf(micSensitivityFrame(level)))
        persist()
    }

    // -------------------------------------------------------------------- timer
    fun startTimer(minutes: Int, turnOn: Boolean) {
        if (minutes <= 0) return
        timerJob?.cancel()
        val roles = _state.value.target.roles.toList()
        val total = minutes * 60
        val now = System.currentTimeMillis()
        val timer = TimerUi(now + total * 1000L, total, total, turnOn, roles)
        _state.update { it.copy(timer = timer) }
        showToast(if (turnOn) "Таймер: включение через $minutes мин." else "Таймер: выключение через $minutes мин.")
        timerJob = viewModelScope.launch {
            while (true) {
                val remain = (timer.endsAt - System.currentTimeMillis()).coerceAtLeast(0)
                _state.update { it.copy(timer = it.timer?.copy(remainingSeconds = (remain / 1000).toInt())) }
                if (remain <= 0) break
                delay(1000)
            }
            val ok = setPowerFor(roles, turnOn)
            _state.update { it.copy(timer = null) }
            showToast(if (ok) "Таймер выполнен: свет " + (if (turnOn) "включён." else "выключен.") else "Таймер: подключённых устройств уже нет.")
            timerJob = null
        }
    }

    fun cancelTimer() {
        timerJob?.cancel()
        timerJob = null
        _state.update { it.copy(timer = null) }
        showToast("Таймер отменён.")
    }

    // ---------------------------------------------------------------------- mic
    fun startMic(): Boolean = micMonitor.start()

    fun stopMic() = micMonitor.stop()

    fun setMicThreshold(percent: Int) {
        val v = percent.coerceIn(0, 100)
        prefs.edit().putInt("mic_threshold", v).apply()
        micMonitor.setThreshold(v)
    }

    fun setMicListening(enabled: Boolean) {
        micMonitor.setListening(enabled)
    }

    fun clearMicError() = micMonitor.clearError()

    override fun onCleared() {
        timerJob?.cancel()
        micMonitor.dispose()
        ble.shutdown()
        super.onCleared()
    }
}
