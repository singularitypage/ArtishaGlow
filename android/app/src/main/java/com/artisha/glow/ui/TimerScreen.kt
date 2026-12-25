package com.artisha.glow.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.artisha.glow.GlowUiState
import com.artisha.glow.GlowViewModel
import java.util.Locale

private val DURATION_CHOICES = listOf(15, 30, 60, 120)

@Composable
fun TimerScreen(vm: GlowViewModel, state: GlowUiState) {
    val timer = state.timer
    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 18.dp)
            .padding(top = 10.dp, bottom = 28.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        ScreenHeader("Таймер", "Выключить или включить свет через заданное время.")
        if (timer != null) {
            ActiveTimer(vm, state)
        } else {
            TimerSetup(vm, state)
        }
        GlowCard(padding = 14.dp) {
            Text(
                "Таймер работает, пока Android не закрыл приложение. Для глобального расписания по дням недели пока используйте Windows-версию.",
                color = GlowColors.Muted,
                fontSize = 11.5.sp,
                lineHeight = 16.sp,
            )
        }
    }
}

@Composable
private fun TimerSetup(vm: GlowViewModel, state: GlowUiState) {
    var turnOn by rememberSaveable { mutableStateOf(false) }
    var choice by rememberSaveable { mutableIntStateOf(1) }
    GlowCard(padding = 16.dp) {
        SectionKicker("Новый таймер")
        Spacer(Modifier.height(9.dp))
        Text("Цель: " + state.target.labelRu, color = GlowColors.Text, fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
        val connected = state.target.roles.filter { state.device(it).isConnected }
        Text(
            if (connected.isEmpty()) "Сейчас нет подключения к устройствам выбранной цели."
            else "Подключено: " + connected.joinToString(", ") { it.labelRu },
            color = if (connected.isEmpty()) GlowColors.Warning else GlowColors.Muted,
            fontSize = 11.5.sp,
            modifier = Modifier.padding(top = 2.dp),
        )
        Spacer(Modifier.height(12.dp))
        SectionKicker("Действие")
        Spacer(Modifier.height(5.dp))
        Segmented(listOf("Выключить", "Включить"), if (turnOn) 1 else 0, { turnOn = it == 1 })
        Spacer(Modifier.height(12.dp))
        SectionKicker("Через сколько")
        Spacer(Modifier.height(5.dp))
        Segmented(DURATION_CHOICES.map { it.toString() + " мин" }, choice, { choice = it })
        Spacer(Modifier.height(14.dp))
        Button(
            onClick = { vm.startTimer(DURATION_CHOICES[choice], turnOn) },
            modifier = Modifier.fillMaxWidth(),
            shape = RoundedCornerShape(14.dp),
            colors = ButtonDefaults.buttonColors(containerColor = GlowColors.Accent, contentColor = GlowColors.OnAccent),
        ) {
            Text("Запустить таймер", fontWeight = FontWeight.SemiBold)
        }
    }
}

@Composable
private fun ActiveTimer(vm: GlowViewModel, state: GlowUiState) {
    val timer = state.timer ?: return
    val progress = if (timer.totalSeconds > 0) (timer.remainingSeconds.toFloat() / timer.totalSeconds).coerceIn(0f, 1f) else 0f
    GlowCard(padding = 18.dp, borderColor = GlowColors.Accent.copy(alpha = 0.42f)) {
        SectionKicker(if (timer.turnOn) "Включение света" else "Выключение света")
        Spacer(Modifier.height(10.dp))
        Text(
            formatSeconds(timer.remainingSeconds),
            color = GlowColors.AccentHi,
            fontSize = 48.sp,
            fontWeight = FontWeight.SemiBold,
            fontFamily = FontFamily.Monospace,
        )
        Spacer(Modifier.height(8.dp))
        LinearProgressIndicator(
            progress = { progress },
            color = GlowColors.Accent,
            trackColor = GlowColors.Surface3,
            modifier = Modifier.fillMaxWidth().height(6.dp),
        )
        Spacer(Modifier.height(12.dp))
        Text(
            "Когда время выйдет: " + (if (timer.turnOn) "включить" else "выключить") + " — " + timer.roles.joinToString(", ") { it.labelRu },
            color = GlowColors.TextSoft,
            fontSize = 12.5.sp,
        )
        Spacer(Modifier.height(12.dp))
        OutlinedButton(
            onClick = { vm.cancelTimer() },
            modifier = Modifier.fillMaxWidth(),
            shape = RoundedCornerShape(14.dp),
        ) {
            Text("Отменить таймер", fontWeight = FontWeight.SemiBold)
        }
    }
}

private fun formatSeconds(total: Int): String {
    val sec = total.coerceAtLeast(0)
    val h = sec / 3600
    val m = (sec % 3600) / 60
    val s = sec % 60
    return String.format(Locale.US, "%02d:%02d:%02d", h, m, s)
}
