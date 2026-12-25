package com.artisha.glow.ui

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.RadioButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.artisha.glow.BrightnessDialect
import com.artisha.glow.BuildConfig
import com.artisha.glow.GlowRole
import com.artisha.glow.GlowUiState
import com.artisha.glow.GlowViewModel

@Composable
fun MoreScreen(vm: GlowViewModel, state: GlowUiState) {
    val uri = LocalUriHandler.current
    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 18.dp)
            .padding(top = 10.dp, bottom = 28.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        ScreenHeader("Ещё", "Диалект яркости, подключение, состояние и сведения о приложении.")

        GlowCard(padding = 15.dp) {
            SectionKicker("Диалект яркости MELK-OA10")
            Spacer(Modifier.height(4.dp))
            Text(
                "Если авто-режим не даёт ожидаемой яркости, выберите вариант прошивки. Меняется только команда яркости гирлянды.",
                color = GlowColors.Muted,
                fontSize = 11.5.sp,
                lineHeight = 15.5.sp,
            )
            Spacer(Modifier.height(6.dp))
            BrightnessDialect.entries.forEach { dialect ->
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clickable { vm.setDialect(dialect) }
                        .padding(vertical = 1.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    RadioButton(selected = state.dialect == dialect, onClick = { vm.setDialect(dialect) })
                    Column(Modifier.weight(1f)) {
                        Text(
                            when (dialect) {
                                BrightnessDialect.AUTO -> "Авто · все известные варианты"
                                BrightnessDialect.OFFICIAL -> "Lotus Lamp X"
                                BrightnessDialect.V04 -> "MELK v04"
                                BrightnessDialect.LEGACY -> "Классический"
                                BrightnessDialect.V07 -> "MELK v07"
                            },
                            color = GlowColors.Text, fontSize = 13.sp, fontWeight = FontWeight.Medium,
                        )
                        if (dialect != BrightnessDialect.AUTO) {
                            Text(dialect.labelRu, color = GlowColors.Muted, fontSize = 10.sp)
                        }
                    }
                }
            }
        }

        GlowCard(padding = 15.dp) {
            SectionKicker("Подключение и GATT")
            for (role in GlowRole.entries) {
                val d = state.device(role)
                Spacer(Modifier.height(7.dp))
                Row(verticalAlignment = Alignment.CenterVertically) {
                    StatusDot(
                        if (d.isConnected) GlowColors.Success else if (d.status.name == "ERROR") GlowColors.Danger else GlowColors.Muted2,
                        8.dp,
                    )
                    Spacer(Modifier.width(7.dp))
                    Text(role.labelRu, color = GlowColors.Text, fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
                    if (d.name.isNotBlank() && d.name != role.labelRu) {
                        Spacer(Modifier.width(7.dp))
                        Text(d.name, color = GlowColors.Muted, fontSize = 11.sp)
                    }
                }
                Text(
                    (if (d.address.isBlank()) "адрес появится после подключения" else d.address) +
                        " · " + shortGatt(d.gattServices),
                    color = GlowColors.Muted2,
                    fontSize = 10.5.sp,
                )
                if (d.message.isNotBlank()) Text(d.message, color = if (d.status.name == "ERROR") GlowColors.Danger else GlowColors.Muted, fontSize = 11.sp)
            }
            Spacer(Modifier.height(8.dp))
            Text(
                "Используется только сервис 0xFFF0 и характеристика 0xFFF3. Сервиса батареи 0x180F и аудиохарактеристик нет — поэтому вольтаж и микрофон устройств недоступны.",
                color = GlowColors.Muted,
                fontSize = 11.sp,
                lineHeight = 15.sp,
            )
        }

        GlowCard(padding = 15.dp) {
            SectionKicker("Что перенесено в Android")
            Spacer(Modifier.height(5.dp))
            for (line in listOf(
                "BLE-протокол ELK-BLEDOM и MELK-OA10, поиск и подключение обоих устройств",
                "Цвет, яркость, Boost, скорость, быстрые сцены",
                "22 классических эффекта, 234 узора, 8 микрофонных режимов",
                "Метр голоса телефона, порог и прослушивание в динамике",
                "Сессионный таймер включения/выключения и диалекты яркости",
            )) BulletLine(line, GlowColors.TextSoft)
            Spacer(Modifier.height(7.dp))
            Text("В бете пока нет:", color = GlowColors.TextSoft, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
            Text(
                "расписания по дням недели, автозапуска, избранного и инженерной HEX-консоли. Они есть в Windows-версии.",
                color = GlowColors.Muted, fontSize = 11.5.sp, lineHeight = 15.sp,
            )
        }

        GlowCard(padding = 15.dp) {
            SectionKicker("О приложении")
            Text("Artisha Glow для Android", style = MaterialTheme.typography.titleMedium, color = GlowColors.Text, modifier = Modifier.padding(top = 4.dp))
            Text("Версия " + BuildConfig.VERSION_NAME + " · beta", color = GlowColors.AccentHi, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
            Spacer(Modifier.height(5.dp))
            Text(
                "Нативный порт Windows-версии 1.1.0. Kotlin, Jetpack Compose и Bluetooth Low Energy.",
                color = GlowColors.Muted, fontSize = 11.5.sp, lineHeight = 15.sp,
            )
            Spacer(Modifier.height(8.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(
                    onClick = { uri.openUri("https://github.com/" + BuildConfig.GITHUB_REPO) },
                    colors = ButtonDefaults.buttonColors(containerColor = GlowColors.Accent, contentColor = GlowColors.OnAccent),
                    shape = RoundedCornerShape(12.dp),
                ) { Text("GitHub", fontWeight = FontWeight.SemiBold) }
                OutlinedButton(
                    onClick = { uri.openUri(BuildConfig.RELEASE_URL) },
                    shape = RoundedCornerShape(12.dp),
                ) { Text("Релизы") }
            }
        }
        Text(
            "Данные хранятся только на телефоне. Звук с микрофона обрабатывается в памяти и не записывается.",
            color = GlowColors.Muted2,
            fontSize = 11.sp,
            lineHeight = 15.sp,
            modifier = Modifier.padding(horizontal = 4.dp),
        )
    }
}

private fun shortGatt(services: List<String>): String {
    if (services.isEmpty()) return "GATT: —"
    val ids = services.map { uuid ->
        if (uuid.endsWith("-0000-1000-8000-00805f9b34fb") && uuid.length == 36) "0x" + uuid.substring(4, 8).uppercase()
        else uuid.take(8).uppercase()
    }.distinct()
    return "GATT: " + ids.joinToString(" · ")
}
