package com.artisha.glow.ui

import android.Manifest
import android.content.pm.PackageManager
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Mic
import androidx.compose.material.icons.filled.MicOff
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.content.ContextCompat
import com.artisha.glow.BleStatus
import com.artisha.glow.GlowRole
import com.artisha.glow.GlowUiState
import com.artisha.glow.GlowViewModel
import com.artisha.glow.MicUiState
import java.util.Locale
import kotlin.math.roundToInt

@Composable
fun SensorsScreen(
    vm: GlowViewModel,
    state: GlowUiState,
    onOpenMicModes: () -> Unit = {},
) {
    val mic by vm.micState.collectAsState()
    val context = LocalContext.current
    val permissionLauncher = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        if (granted) vm.startMic() else vm.notify("Без разрешения на микрофон метр голоса не запустить.")
    }
    val onToggleMic: () -> Unit = {
        if (mic.running) vm.stopMic()
        else if (ContextCompat.checkSelfPermission(context, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) vm.startMic()
        else permissionLauncher.launch(Manifest.permission.RECORD_AUDIO)
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 18.dp)
            .padding(top = 10.dp, bottom = 28.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        ScreenHeader("Датчики и звук", "Проверка GATT и честный статус напряжения. Живой метр голоса — с микрофона телефона.")
        VoltageCard(state)
        DeviceMicCard(onOpenMicModes)
        PhoneMicCard(vm, mic, onToggleMic)
    }
}

@Composable
private fun VoltageCard(state: GlowUiState) {
    GlowCard(padding = 15.dp) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text("Напряжение", style = MaterialTheme.typography.titleMedium, color = GlowColors.Text)
            Spacer(Modifier.weight(1f))
            Tag("НЕДОСТУПНО", GlowColors.Warning)
        }
        Spacer(Modifier.height(9.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            VoltageTile(GlowRole.STRIP, state, Modifier.weight(1f))
            VoltageTile(GlowRole.GARLAND, state, Modifier.weight(1f))
        }
        Spacer(Modifier.height(10.dp))
        Text(
            "В GATT обоих контроллеров нет сервиса батареи 0x180F и характеристики напряжения. В протоколе ELK/MELK нет команды чтения вольтажа. Приложение не выдумывает значение: для реального измерения нужен внешний USB-мультиметр.",
            color = GlowColors.Muted,
            fontSize = 11.5.sp,
            lineHeight = 16.sp,
        )
    }
}

@Composable
private fun VoltageTile(role: GlowRole, state: GlowUiState, modifier: Modifier = Modifier) {
    val device = state.device(role)
    val hasBattery = device.gattServices.any { it.startsWith("0000180f") }
    Column(
        modifier
            .clip(RoundedCornerShape(14.dp))
            .background(GlowColors.Surface2)
            .padding(11.dp)
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            StatusDot(if (device.isConnected) GlowColors.Success else GlowColors.Muted2, 7.dp)
            Spacer(Modifier.width(6.dp))
            Text(role.labelRu, color = GlowColors.TextSoft, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
        }
        Text("—", color = GlowColors.Text, fontSize = 34.sp, fontWeight = FontWeight.SemiBold)
        Text(
            if (hasBattery) "0x180F найден" else "Нет телеметрии",
            color = if (hasBattery) GlowColors.Success else GlowColors.Warning,
            fontSize = 11.sp,
        )
        Spacer(Modifier.height(5.dp))
        Text(gattSummary(device.gattServices), color = GlowColors.Muted, fontSize = 10.sp, lineHeight = 13.sp)
    }
}

@Composable
private fun DeviceMicCard(onOpenMicModes: () -> Unit) {
    GlowCard(padding = 15.dp) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text("Микрофон устройств", style = MaterialTheme.typography.titleMedium, color = GlowColors.Text)
            Spacer(Modifier.weight(1f))
            Tag("ПОТОКА НЕТ", GlowColors.Warning)
        }
        Spacer(Modifier.height(8.dp))
        Text(
            "У ELK-BLEDOM встроенного микрофона нет. MELK-OA10 умеет 8 звуковых режимов и настройку чувствительности, но не передаёт по BLE звук или уровень голоса.",
            color = GlowColors.TextSoft,
            fontSize = 12.sp,
            lineHeight = 16.sp,
        )
        TextButton(onClick = onOpenMicModes, colors = ButtonDefaults.textButtonColors(contentColor = GlowColors.Accent)) {
            Text("Открыть микрофонные режимы гирлянды →", fontWeight = FontWeight.SemiBold)
        }
    }
}

@Composable
private fun PhoneMicCard(vm: GlowViewModel, mic: MicUiState, onToggleMic: () -> Unit) {
    GlowCard(padding = 15.dp) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text("Микрофон телефона", style = MaterialTheme.typography.titleMedium, color = GlowColors.Text)
            Spacer(Modifier.weight(1f))
            Tag(if (mic.running) "ЗАХВАТ" else "ВЫКЛ", if (mic.running) GlowColors.Success else GlowColors.Muted)
        }
        Spacer(Modifier.height(6.dp))
        Text(
            "Это не микрофон гирлянды или ленты — это вход вашей звуковой карты. Захват идёт только в памяти, аудио не записывается. Так можно проверить чувствительность своего голоса.",
            color = GlowColors.Muted,
            fontSize = 11.5.sp,
            lineHeight = 15.5.sp,
        )
        Spacer(Modifier.height(10.dp))
        Button(
            onClick = onToggleMic,
            modifier = Modifier.fillMaxWidth(),
            shape = RoundedCornerShape(14.dp),
            colors = ButtonDefaults.buttonColors(containerColor = GlowColors.Accent, contentColor = GlowColors.OnAccent),
        ) {
            Icon(if (mic.running) Icons.Filled.MicOff else Icons.Filled.Mic, contentDescription = null, modifier = Modifier.size(18.dp))
            Spacer(Modifier.width(8.dp))
            Text(if (mic.running) "Остановить микрофон" else "Включить микрофон", fontWeight = FontWeight.SemiBold)
        }
        mic.error?.let {
            Spacer(Modifier.height(7.dp))
            Text(it, color = GlowColors.Danger, fontSize = 12.sp, lineHeight = 16.sp)
        }
        Spacer(Modifier.height(10.dp))
        Row(verticalAlignment = Alignment.Bottom) {
            Text(mic.reading.level.toString(), color = GlowColors.Text, fontSize = 44.sp, fontWeight = FontWeight.SemiBold)
            Text("%", color = GlowColors.Muted, fontSize = 14.sp, modifier = Modifier.padding(start = 2.dp, bottom = 10.dp))
            Spacer(Modifier.width(10.dp))
            Tag(if (mic.reading.voice) "ГОЛОС ОБНАРУЖЕН" else "ТИШИНА", if (mic.reading.voice) GlowColors.Success else GlowColors.Muted)
            Spacer(Modifier.weight(1f))
            Column(horizontalAlignment = Alignment.End, modifier = Modifier.padding(bottom = 5.dp)) {
                Text(formatDb(mic.reading.db), color = GlowColors.TextSoft, fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
                Text("пик " + formatDb(mic.reading.peakDb), color = GlowColors.Muted, fontSize = 10.5.sp)
            }
        }
        Spacer(Modifier.height(2.dp))
        VoiceMeter(
            level = mic.reading.level,
            peak = mic.reading.peak,
            thresholdPercent = thresholdPercent(mic.threshold),
        )
        val thresholdDb = thresholdDb(mic.threshold)
        Spacer(Modifier.height(3.dp))
        CommitSlider(
            label = "Чувствительность голоса",
            value = mic.threshold,
            range = 0..100,
            suffix = "%",
        ) { vm.setMicThreshold(it) }
        Text(
            "Порог срабатывания: " + String.format(Locale.US, "%.0f", thresholdDb) + " dBFS. Выше чувствительность — тише голос срабатывает.",
            color = GlowColors.Muted,
            fontSize = 11.sp,
        )
        Spacer(Modifier.height(8.dp))
        Row(verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text("Прослушивать в динамике", color = GlowColors.Text, fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
                Text("Лучше надеть наушники — иначе возможна акустическая обратная связь.", color = GlowColors.Muted, fontSize = 11.sp, lineHeight = 14.sp)
            }
            Switch(checked = mic.listening, onCheckedChange = { vm.setMicListening(it) }, enabled = mic.running)
        }
        Spacer(Modifier.height(5.dp))
        Text("Микрофон останавливается при уходе с этой вкладки и при сворачивании приложения.", color = GlowColors.Muted2, fontSize = 10.5.sp)
    }
}

private fun gattSummary(services: List<String>): String {
    if (services.isEmpty()) return "GATT появится после подключения"
    val short = services.map { uuid ->
        if (uuid.endsWith("-0000-1000-8000-00805f9b34fb") && uuid.length == 36) "0x" + uuid.substring(4, 8).uppercase()
        else uuid.take(8).uppercase()
    }.distinct()
    val hasBattery = services.any { it.startsWith("0000180f") }
    return "GATT: " + short.joinToString(" · ") + (if (hasBattery) "" else " · 0x180F нет")
}

private fun thresholdDb(percent: Int): Float = -15f - (percent.coerceIn(0, 100) / 100f) * 45f
private fun thresholdPercent(percent: Int): Float = ((thresholdDb(percent) + 60f) / 60f * 100f).coerceIn(0f, 100f)

private fun formatDb(db: Float): String {
    if (db <= -119f) return "— dBFS"
    return String.format(Locale.US, "%.1f", db).replace('.', ',') + " dBFS"
}
