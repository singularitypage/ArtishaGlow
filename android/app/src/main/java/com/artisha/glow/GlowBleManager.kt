package com.artisha.glow

import android.annotation.SuppressLint
import android.bluetooth.BluetoothAdapter
import android.bluetooth.BluetoothDevice
import android.bluetooth.BluetoothGatt
import android.bluetooth.BluetoothGattCallback
import android.bluetooth.BluetoothGattCharacteristic
import android.bluetooth.BluetoothManager
import android.bluetooth.BluetoothProfile
import android.bluetooth.BluetoothStatusCodes
import android.bluetooth.le.BluetoothLeScanner
import android.bluetooth.le.ScanCallback
import android.bluetooth.le.ScanResult
import android.bluetooth.le.ScanSettings
import android.content.Context
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow

enum class BleStatus { IDLE, SCANNING, CONNECTING, CONNECTED, ERROR }

data class DeviceConnection(
    val role: GlowRole,
    val name: String = role.labelRu,
    val address: String = "",
    val status: BleStatus = BleStatus.IDLE,
    val message: String = "",
    val gattServices: List<String> = emptyList(),
) {
    val isConnected: Boolean get() = status == BleStatus.CONNECTED
}

/**
 * BLE-менеджер для ELK-BLEDOM (лента) и MELK-OA10 (гирлянда).
 *
 * Android-версия не использует bonding: контроллеры не требуют сопряжения.
 * Из GATT используются сервис 0xFFF0 и характеристика 0xFFF3. Команды
 * отправляются последовательно с WRITE_TYPE_NO_RESPONSE — как в Windows-версии.
 */
class GlowBleManager(context: Context) {
    private val appContext = context.applicationContext
    private val manager: BluetoothManager? = appContext.getSystemService(BluetoothManager::class.java)
    val adapter: BluetoothAdapter? = try { manager?.adapter } catch (_: Exception) { null }

    private val main = Handler(Looper.getMainLooper())
    private val _devices = MutableStateFlow(makeInitialDevices())
    val devices: StateFlow<Map<GlowRole, DeviceConnection>> = _devices

    private val sessions: Map<GlowRole, Session> = mapOf(
        GlowRole.STRIP to Session(GlowRole.STRIP),
        GlowRole.GARLAND to Session(GlowRole.GARLAND),
    )

    private var scanning = false
    private var scanStopRunnable: Runnable? = null

    fun isSupported(): Boolean = adapter != null

    fun isBluetoothEnabled(): Boolean = try { adapter?.isEnabled == true } catch (_: Exception) { false }

    private fun scanner(): BluetoothLeScanner? = try { adapter?.bluetoothLeScanner } catch (_: Exception) { null }

    private fun update(role: GlowRole, transform: (DeviceConnection) -> DeviceConnection) {
        val old = _devices.value[role] ?: DeviceConnection(role)
        _devices.value = _devices.value.toMutableMap().also { it[role] = transform(old) }
    }

    private val scanCallback = object : ScanCallback() {
        override fun onScanResult(callbackType: Int, result: ScanResult) {
            main.post { handleScanResult(result) }
        }

        override fun onScanFailed(errorCode: Int) {
            main.post {
                scanning = false
                for (role in GlowRole.entries) {
                    val d = _devices.value[role] ?: continue
                    if (d.status == BleStatus.SCANNING) {
                        update(role) { it.copy(status = BleStatus.ERROR, message = "Ошибка сканирования ($errorCode)") }
                    }
                }
            }
        }
    }

    /** Запуск поиска. Права BLUETOOTH_SCAN/CONNECT должны быть уже выданы. */
    @SuppressLint("MissingPermission")
    fun startScan(): Boolean {
        val adapter = adapter
        if (adapter == null) {
            setAllIdle("Bluetooth LE не поддерживается на этом устройстве")
            return false
        }
        if (!isBluetoothEnabled()) {
            setAllIdle("Bluetooth выключен")
            return false
        }
        if (scanning) return true
        scanning = true
        for (role in GlowRole.entries) {
            val d = _devices.value.getValue(role)
            if (d.status == BleStatus.CONNECTED || d.status == BleStatus.CONNECTING) continue
            update(role) { it.copy(status = BleStatus.SCANNING, message = "") }
        }
        val sc = scanner()
        if (sc == null) {
            scanning = false
            setAllIdle("Bluetooth выключен")
            return false
        }
        val settings = ScanSettings.Builder()
            .setScanMode(ScanSettings.SCAN_MODE_LOW_LATENCY)
            .setReportDelay(0L)
            .build()
        try {
            sc.startScan(null, settings, scanCallback)
        } catch (e: SecurityException) {
            scanning = false
            setAllIdle("Нет разрешения на поиск Bluetooth-устройств")
            return false
        } catch (e: Exception) {
            scanning = false
            setAllIdle("Не удалось начать поиск: ${e.message ?: "ошибка"}")
            return false
        }
        val stop = Runnable { stopScan() }
        scanStopRunnable = stop
        main.postDelayed(stop, 12000L)
        return true
    }

    private fun setAllIdle(message: String) {
        for (role in GlowRole.entries) {
            val d = _devices.value.getValue(role)
            if (d.status != BleStatus.CONNECTED) update(role) { it.copy(status = BleStatus.IDLE, message = message) }
        }
    }

    @SuppressLint("MissingPermission")
    fun stopScan() {
        if (!scanning) return
        scanning = false
        scanStopRunnable?.let { main.removeCallbacks(it) }
        scanStopRunnable = null
        try { scanner()?.stopScan(scanCallback) } catch (_: Exception) { }
        for (role in GlowRole.entries) {
            val d = _devices.value[role] ?: continue
            if (d.status == BleStatus.SCANNING) {
                update(role) { it.copy(status = BleStatus.IDLE, message = "Не найдено") }
            }
        }
    }

    @SuppressLint("MissingPermission")
    private fun handleScanResult(result: ScanResult) {
        if (!scanning) return
        val name = try {
            (result.scanRecord?.deviceName ?: result.device.name)?.trim()
        } catch (_: Exception) { null }
        val role = classifyBleName(name) ?: return
        val session = sessions[role] ?: return
        if (session.gatt != null || session.connecting) return
        val now = SystemClock.elapsedRealtime()
        if (now - session.lastAttemptAt < 2500L) return
        session.lastAttemptAt = now

        session.connecting = true
        session.bleName = name ?: role.labelRu
        session.address = try { result.device.address } catch (_: Exception) { "" }
        update(role) {
            it.copy(name = session.bleName.orEmpty().ifBlank { role.labelRu }, address = session.address, status = BleStatus.CONNECTING, message = "Подключение…")
        }
        val gatt = try {
            result.device.connectGatt(appContext, false, session.callback, BluetoothDevice.TRANSPORT_LE)
        } catch (e: Exception) { null }
        if (gatt == null) {
            session.connecting = false
            update(role) { it.copy(status = BleStatus.ERROR, message = "Не удалось начать подключение") }
            return
        }
        session.gatt = gatt
        session.scheduleTimeout(15000L) { fail(session, "Не удалось подключиться: таймаут") }
        val busyEverywhere = GlowRole.entries.all { r ->
            val s = sessions.getValue(r)
            s.gatt != null || s.connecting || _devices.value.getValue(r).status == BleStatus.CONNECTED
        }
        if (busyEverywhere) stopScan()
    }

    @SuppressLint("MissingPermission")
    private fun onConnectionState(session: Session, gatt: BluetoothGatt, status: Int, newState: Int) {
        if (session.gatt !== gatt) return
        if (newState == BluetoothProfile.STATE_CONNECTED) {
            session.disconnectUnexpected = false
            update(session.role) { it.copy(status = BleStatus.CONNECTING, message = "Читаю GATT…") }
            session.scheduleTimeout(12000L) { fail(session, "Не удалось прочитать GATT: таймаут") }
            try {
                if (!gatt.discoverServices()) fail(session, "Не удалось запустить discoverServices")
            } catch (e: Exception) {
                fail(session, "Ошибка GATT: ${e.message ?: "discoverServices"}")
            }
        } else if (newState == BluetoothProfile.STATE_DISCONNECTED) {
            val wasConnected = _devices.value.getValue(session.role).status == BleStatus.CONNECTED
            val textual = when {
                status == BluetoothGatt.GATT_SUCCESS -> if (wasConnected) "Связь потеряна · нажмите «Найти»" else "Не удалось подключиться"
                else -> "Не удалось подключиться (код $status)"
            }
            fail(session, textual, close = true)
        }
    }

    private fun onServicesDiscovered(session: Session, gatt: BluetoothGatt, status: Int) {
        if (session.gatt !== gatt) return
        if (status != BluetoothGatt.GATT_SUCCESS) {
            fail(session, "Не удалось прочитать GATT (код $status)")
            return
        }
        val services = gatt.services
        val char = services.flatMap { it.characteristics }.firstOrNull { it.uuid == WRITE_UUID }
        if (char == null) {
            fail(session, "Нет характеристики FFF3 — контроллер не поддерживается")
            return
        }
        session.writeChar = char
        session.timeout?.let { main.removeCallbacks(it) }
        session.timeout = null
        session.connecting = false
        session.ready = true
        update(session.role) {
            it.copy(
                name = session.bleName ?: it.name,
                address = session.address.ifBlank { gatt.device.address },
                status = BleStatus.CONNECTED,
                message = "",
                gattServices = services.map { service -> service.uuid.toString().lowercase() },
            )
        }
        try { gatt.requestConnectionPriority(BluetoothGatt.CONNECTION_PRIORITY_HIGH) } catch (_: Exception) { }
    }

    @SuppressLint("MissingPermission")
    private fun onWriteComplete(session: Session, gatt: BluetoothGatt, status: Int) {
        if (session.gatt !== gatt) return
        session.writing = false
        if (status != BluetoothGatt.GATT_SUCCESS) {
            session.queue.clear()
            update(session.role) { it.copy(message = "Ошибка отправки команды (код $status)") }
            return
        }
        writeNext(session)
    }

    private fun fail(session: Session, message: String, close: Boolean = true) {
        session.timeout?.let { main.removeCallbacks(it) }
        session.timeout = null
        val gatt = session.gatt
        session.gatt = null
        session.writeChar = null
        session.writing = false
        session.connecting = false
        session.ready = false
        session.queue.clear()
        if (gatt != null) {
            try { gatt.disconnect() } catch (_: Exception) { }
            try { gatt.close() } catch (_: Exception) { }
        }
        update(session.role) { it.copy(status = BleStatus.ERROR, message = message) }
    }

    /** Поставить кадры в последовательную очередь устройства. */
    fun send(role: GlowRole, frames: List<ByteArray>): Boolean {
        val session = sessions[role] ?: return false
        if (session.gatt == null || session.writeChar == null || !session.ready) return false
        if (frames.isEmpty()) return true
        main.post {
            if (session.gatt == null || session.writeChar == null || !session.ready) return@post
            session.queue.addAll(frames)
            writeNext(session)
        }
        return true
    }

    @SuppressLint("MissingPermission")
    private fun writeNext(session: Session) {
        if (session.writing) return
        val gatt = session.gatt ?: return
        val ch = session.writeChar ?: return
        if (session.queue.isEmpty()) return
        val data = session.queue.removeFirst()
        session.writing = true
        val ok = try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                gatt.writeCharacteristic(ch, data, BluetoothGattCharacteristic.WRITE_TYPE_NO_RESPONSE) == BluetoothStatusCodes.SUCCESS
            } else {
                @Suppress("DEPRECATION")
                run {
                    ch.writeType = BluetoothGattCharacteristic.WRITE_TYPE_NO_RESPONSE
                    ch.value = data
                    gatt.writeCharacteristic(ch)
                }
            }
        } catch (e: SecurityException) {
            false
        } catch (e: Exception) {
            false
        }
        if (!ok) {
            session.writing = false
            session.queue.clear()
            update(session.role) { it.copy(message = "Не удалось отправить команду") }
        }
    }

    @SuppressLint("MissingPermission")
    fun shutdown() {
        stopScan()
        main.removeCallbacksAndMessages(null)
        for (session in sessions.values) {
            session.timeout?.let { main.removeCallbacks(it) }
            session.timeout = null
            val g = session.gatt
            session.gatt = null
            session.writeChar = null
            session.ready = false
            session.connecting = false
            session.writing = false
            session.queue.clear()
            if (g != null) {
                try { g.disconnect() } catch (_: Exception) { }
                try { g.close() } catch (_: Exception) { }
            }
        }
    }

    private inner class Session(val role: GlowRole) {
        var gatt: BluetoothGatt? = null
        var writeChar: BluetoothGattCharacteristic? = null
        var bleName: String? = null
        var address: String = ""
        var connecting = false
        var ready = false
        var writing = false
        var timeout: Runnable? = null
        var disconnectUnexpected = false
        var lastAttemptAt = 0L
        val queue = ArrayDeque<ByteArray>()

        fun scheduleTimeout(delay: Long, action: () -> Unit) {
            timeout?.let { main.removeCallbacks(it) }
            val r = Runnable { timeout = null; action() }
            timeout = r
            main.postDelayed(r, delay)
        }

        val callback = object : BluetoothGattCallback() {
            override fun onConnectionStateChange(gatt: BluetoothGatt, status: Int, newState: Int) {
                main.post { onConnectionState(this@Session, gatt, status, newState) }
            }

            override fun onServicesDiscovered(gatt: BluetoothGatt, status: Int) {
                main.post { onServicesDiscovered(this@Session, gatt, status) }
            }

            override fun onCharacteristicWrite(gatt: BluetoothGatt, characteristic: BluetoothGattCharacteristic?, status: Int) {
                main.post { onWriteComplete(this@Session, gatt, status) }
            }
        }
    }

    private companion object {
        fun makeInitialDevices(): Map<GlowRole, DeviceConnection> =
            GlowRole.entries.associateWith { DeviceConnection(role = it) }
    }
}
