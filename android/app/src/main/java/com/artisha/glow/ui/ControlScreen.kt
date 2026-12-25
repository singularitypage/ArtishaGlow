package com.artisha.glow.ui

import android.graphics.Color as AndroidColor
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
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
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Bolt
import androidx.compose.material.icons.filled.PowerSettingsNew
import androidx.compose.material.icons.filled.Search
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.artisha.glow.BleStatus
import com.artisha.glow.DeviceConnection
import com.artisha.glow.GlowRole
import com.artisha.glow.GlowUiState
import com.artisha.glow.GlowTarget
import com.artisha.glow.GlowViewModel
import com.artisha.glow.QUICK_SCENES
import com.artisha.glow.GlowScene
import kotlin.math.roundToInt

private val SWATCHES = listOf(
    "#FFFFFF" to "Белый",
    "#FFD27D" to "Тёплый",
    "#FF7A59" to "Оранжевый",
    "#FF8DC5" to "Розовый",
    "#C084FC" to "Сирень",
    "#97B0FF" to "Лаванда",
    "#63D7FF" to "Лёд",
    "#55E0B3" to "Мята",
)

@Composable
fun ControlScreen(
    vm: GlowViewModel,
    state: GlowUiState,
    onScan: () -> Unit = {},
) {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 18.dp)
            .padding(top = 10.dp, bottom = 28.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        ScreenHeader("Artisha Glow", "Bluetooth-свет · Android")
        ConnectionCard(state, onScan)
        TargetAndPower(vm, state)
        ColorCard(vm, state)
        BrightnessCard(vm, state)
        SpeedCard(vm, state)
        ScenesCard(vm)
        Text(
            "Состояние не читается с контроллеров: приложение показывает последнюю отправленную команду.",
            color = GlowColors.Muted2,
            fontSize = 11.sp,
            lineHeight = 15.sp,
            modifier = Modifier.padding(horizontal = 4.dp),
        )
    }
}

@Composable
private fun ConnectionCard(state: GlowUiState, onScan: () -> Unit) {
    val connected = state.devices.values.count { it.isConnected }
    val scanning = state.devices.values.any { it.status == BleStatus.SCANNING }
    GlowCard(padding = 14.dp) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            SectionKicker("Подключение")
            Spacer(Modifier.weight(1f))
            Tag(
                connected.toString() + " из 2 в сети",
                color = if (connected == 2) GlowColors.Success else if (connected == 0) GlowColors.Muted else GlowColors.Warning,
            )
        }
        Spacer(Modifier.height(10.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            DeviceMini(state.devices[GlowRole.STRIP] ?: DeviceConnection(GlowRole.STRIP), Modifier.weight(1f))
            DeviceMini(state.devices[GlowRole.GARLAND] ?: DeviceConnection(GlowRole.GARLAND), Modifier.weight(1f))
        }
        val errors = state.devices.values.filter { it.status == BleStatus.ERROR && it.message.isNotBlank() }
        for (d in errors) {
            Spacer(Modifier.height(8.dp))
            Text(d.role.labelRu + ": " + d.message, color = GlowColors.Danger, fontSize = 12.sp)
        }
        Spacer(Modifier.height(10.dp))
        Button(
            onClick = onScan,
            enabled = !scanning,
            modifier = Modifier.fillMaxWidth(),
            shape = RoundedCornerShape(14.dp),
            colors = ButtonDefaults.buttonColors(
                containerColor = GlowColors.Accent,
                contentColor = GlowColors.OnAccent,
                disabledContainerColor = GlowColors.Surface3,
                disabledContentColor = GlowColors.Muted,
            ),
        ) {
            if (scanning) {
                CircularProgressIndicator(color = GlowColors.Accent, strokeWidth = 2.dp, modifier = Modifier.size(17.dp))
            } else {
                Icon(Icons.Filled.Search, contentDescription = null, modifier = Modifier.size(18.dp))
            }
            Spacer(Modifier.width(8.dp))
            Text(if (scanning) "Идёт поиск…" else "Найти устройства", fontWeight = FontWeight.SemiBold)
        }
        Spacer(Modifier.height(7.dp))
        Text(
            "Включите ленту и гирлянду. Если они подключены к компьютеру — закройте Windows-версию: контроллер принимает одно соединение. На Android 11 и ниже также включите геолокацию.",
            color = GlowColors.Muted,
            fontSize = 11.5.sp,
            lineHeight = 15.sp,
        )
    }
}

@Composable
private fun DeviceMini(conn: DeviceConnection, modifier: Modifier = Modifier) {
    val statusColor = when (conn.status) {
        BleStatus.CONNECTED -> GlowColors.Success
        BleStatus.SCANNING -> GlowColors.Accent
        BleStatus.CONNECTING -> GlowColors.Warning
        BleStatus.ERROR -> GlowColors.Danger
        BleStatus.IDLE -> GlowColors.Muted2
    }
    val statusText = when (conn.status) {
        BleStatus.CONNECTED -> "в сети"
        BleStatus.SCANNING -> "поиск…"
        BleStatus.CONNECTING -> "подключение…"
        BleStatus.ERROR -> "ошибка"
        BleStatus.IDLE -> "не в сети"
    }
    Column(
        modifier = modifier
            .clip(RoundedCornerShape(14.dp))
            .background(GlowColors.Surface2)
            .padding(11.dp)
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            StatusDot(statusColor, 8.dp)
            Spacer(Modifier.width(6.dp))
            Text(conn.role.labelRu, color = GlowColors.Text, fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
        }
        Spacer(Modifier.height(5.dp))
        Text(statusText, color = statusColor, fontSize = 12.sp)
        if (conn.isConnected) {
            Text(conn.name, color = GlowColors.Muted, fontSize = 10.5.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
        }
    }
}

@Composable
private fun TargetAndPower(vm: GlowViewModel, state: GlowUiState) {
    val targets = GlowTarget.entries
    val selected = targets.indexOf(state.target)
    SectionKicker("Управлять")
    Segmented(targets.map { it.labelRu }, selected, { vm.setTarget(targets[it]) }, modifier = Modifier.padding(top = 2.dp))

    val roles = state.target.roles
    val connected = roles.filter { state.device(it).isConnected }
    val allOn = connected.isNotEmpty() && connected.all { state.isPower(it) }
    Spacer(Modifier.height(8.dp))
    Button(
        onClick = { vm.togglePower() },
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(14.dp),
        colors = ButtonDefaults.buttonColors(
            containerColor = if (allOn) GlowColors.Surface3 else GlowColors.Accent,
            contentColor = if (allOn) GlowColors.Text else GlowColors.OnAccent,
            disabledContainerColor = GlowColors.Surface3,
            disabledContentColor = GlowColors.Muted2,
        ),
        enabled = connected.isNotEmpty(),
    ) {
        Icon(Icons.Filled.PowerSettingsNew, contentDescription = null, modifier = Modifier.size(18.dp))
        Spacer(Modifier.width(8.dp))
        Text(
            when {
                connected.isEmpty() -> "Нет подключения"
                allOn -> "Выключить"
                else -> "Включить"
            },
            fontWeight = FontWeight.SemiBold,
        )
    }
    Spacer(Modifier.height(4.dp))
    Text(
        if (connected.isEmpty()) "Сначала найдите устройства кнопкой выше." else "Команда применяется к выбранной цели: " + state.target.labelRu + ".",
        color = GlowColors.Muted,
        fontSize = 11.5.sp,
    )
}

@Composable
private fun ColorCard(vm: GlowViewModel, state: GlowUiState) {
    val primary = state.target.primaryRole
    val hex = state.color(primary)
    val hsv = remember(hex) { hexToHsv(hex) }
    val hue = hsv[0].roundToInt().coerceIn(0, 360)
    val sat = (hsv[1] * 100f).roundToInt().coerceIn(0, 100)
    val valPart = (hsv[2] * 100f).roundToInt().coerceIn(0, 100)
    val hasConnection = state.target.roles.any { state.device(it).isConnected }
    val swatch = Color(AndroidColor.parseColor(hex))

    GlowCard(padding = 16.dp) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            SectionKicker("Цвет")
            Spacer(Modifier.weight(1f))
            Text(hex, color = GlowColors.AccentHi, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
        }
        Spacer(Modifier.height(10.dp))
        Row(verticalAlignment = Alignment.CenterVertically) {
            Box(
                Modifier
                    .size(54.dp)
                    .clip(RoundedCornerShape(16.dp))
                    .background(swatch)
                    .border(1.dp, GlowColors.BorderStrong, RoundedCornerShape(16.dp))
            )
            Spacer(Modifier.width(12.dp))
            Text(
                "Цвет общий для выбранной цели. Если свет был выключен, он включится автоматически.",
                color = GlowColors.Muted,
                fontSize = 11.5.sp,
                lineHeight = 15.sp,
                modifier = Modifier.weight(1f),
            )
        }
        Spacer(Modifier.height(10.dp))
        Row(
            modifier = Modifier.horizontalScroll(rememberScrollState()),
            horizontalArrangement = Arrangement.spacedBy(9.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            SWATCHES.forEach { (swatchHex, name) ->
                Box(
                    modifier = Modifier
                        .size(32.dp)
                        .clip(CircleShape)
                        .background(Color(AndroidColor.parseColor(swatchHex)))
                        .border(
                            if (swatchHex.equals(hex, ignoreCase = true)) 2.dp else 1.dp,
                            if (swatchHex.equals(hex, ignoreCase = true)) GlowColors.Text else GlowColors.BorderStrong,
                            CircleShape,
                        )
                        .clickable(enabled = hasConnection) { vm.setColor(swatchHex) }
                )
            }
        }
        Spacer(Modifier.height(4.dp))
        CommitSlider("Оттенок", hue, 0..360, "°", enabled = hasConnection) { newValue ->
            val next = hsv.copyOf()
            next[0] = newValue.coerceIn(0, 360).toFloat()
            vm.setColor(hsvToHex(next))
        }
        CommitSlider("Насыщенность", sat, 0..100, "%", enabled = hasConnection) { newValue ->
            val next = hsv.copyOf()
            next[1] = newValue.coerceIn(0, 100) / 100f
            vm.setColor(hsvToHex(next))
        }
        CommitSlider("Светлота", valPart, 0..100, "%", enabled = hasConnection) { newValue ->
            val next = hsv.copyOf()
            next[2] = newValue.coerceIn(0, 100) / 100f
            vm.setColor(hsvToHex(next))
        }
    }
}

@Composable
private fun BrightnessCard(vm: GlowViewModel, state: GlowUiState) {
    val primary = state.target.primaryRole
    val hasGarlandTarget = GlowRole.GARLAND in state.target.roles
    val boostActive = state.boost && hasGarlandTarget
    val range = if (boostActive) 0..255 else 0..100
    val value = state.brightnessOf(primary).coerceIn(range.first, range.last)
    val hasConnection = state.target.roles.any { state.device(it).isConnected }

    GlowCard(padding = 16.dp) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            SectionKicker("Яркость")
            Spacer(Modifier.weight(1f))
            Tag(if (boostActive) "BOOST" else "0–100", color = if (boostActive) GlowColors.Warning else GlowColors.Muted)
        }
        Spacer(Modifier.height(6.dp))
        CommitSlider(
            label = "Уровень",
            value = value,
            range = range,
            suffix = if (boostActive) "" else "%",
            enabled = hasConnection,
        ) { vm.setBrightness(it) }
        if (hasGarlandTarget) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Icon(Icons.Filled.Bolt, contentDescription = null, tint = GlowColors.Warning, modifier = Modifier.size(18.dp))
                Spacer(Modifier.width(8.dp))
                Column(Modifier.weight(1f)) {
                    Text("Boost гирлянды", color = GlowColors.Text, fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
                    Text("Экспериментально: яркость 101–255 в обход шкалы 0–100.", color = GlowColors.Muted, fontSize = 11.sp, lineHeight = 14.sp)
                }
                Switch(checked = state.boost, onCheckedChange = { vm.setBoost(it) })
            }
        } else {
            Text("Boost доступен только для гирлянды.", color = GlowColors.Muted2, fontSize = 11.5.sp)
        }
    }
}

@Composable
private fun SpeedCard(vm: GlowViewModel, state: GlowUiState) {
    val primary = state.target.primaryRole
    val hasConnection = state.target.roles.any { state.device(it).isConnected }
    GlowCard(padding = 16.dp) {
        SectionKicker("Скорость")
        Spacer(Modifier.height(6.dp))
        CommitSlider(
            label = "Анимации",
            value = state.speedOf(primary),
            range = 0..100,
            suffix = "%",
            enabled = hasConnection,
        ) { vm.setSpeed(it) }
    }
}

@Composable
private fun ScenesCard(vm: GlowViewModel) {
    GlowCard(padding = 16.dp) {
        SectionKicker("Быстрые сцены")
        Spacer(Modifier.height(10.dp))
        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            QUICK_SCENES.chunked(3).forEach { chunk ->
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                    chunk.forEach { scene ->
                        SceneButton(scene, Modifier.weight(1f)) { vm.applyScene(scene) }
                    }
                    repeat(3 - chunk.size) { Spacer(Modifier.weight(1f)) }
                }
            }
        }
    }
}

@Composable
private fun SceneButton(scene: GlowScene, modifier: Modifier = Modifier, onClick: () -> Unit) {
    Column(
        modifier = modifier
            .clip(RoundedCornerShape(14.dp))
            .background(GlowColors.Surface2)
            .clickable(onClick = onClick)
            .padding(10.dp)
    ) {
        Box(
            Modifier
                .size(22.dp)
                .clip(CircleShape)
                .background(Color(AndroidColor.parseColor(scene.color)))
        )
        Spacer(Modifier.height(7.dp))
        Text(scene.name, color = GlowColors.Text, fontSize = 12.5.sp, fontWeight = FontWeight.SemiBold, maxLines = 1, overflow = TextOverflow.Ellipsis)
        Text(scene.brightness.toString() + "%", color = GlowColors.Muted, fontSize = 10.5.sp)
    }
}

private fun hexToHsv(hex: String): FloatArray {
    val hsv = FloatArray(3)
    AndroidColor.colorToHSV(AndroidColor.parseColor(hex), hsv)
    return hsv
}

private fun hsvToHex(hsv: FloatArray): String {
    return String.format("#%06X", AndroidColor.HSVToColor(hsv) and 0xFFFFFF)
}
