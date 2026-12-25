package com.artisha.glow.ui

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Search
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.artisha.glow.EffectTab
import com.artisha.glow.GlowEffect
import com.artisha.glow.GlowRole
import com.artisha.glow.GlowUiState
import com.artisha.glow.GlowViewModel

private val EFFECT_GRADIENTS: List<List<Color>> = listOf(
    listOf(Color(0xFF9D7CFF), Color(0xFF5ED4FF)),
    listOf(Color(0xFFFF6CC8), Color(0xFFFFA46B)),
    listOf(Color(0xFF5EF2B0), Color(0xFF62B7FF)),
    listOf(Color(0xFFFFA15E), Color(0xFFFFE680)),
    listOf(Color(0xFFB58CFF), Color(0xFFFF7FB0)),
    listOf(Color(0xFF52D7FF), Color(0xFF9BFFE2)),
    listOf(Color(0xFFFF7E78), Color(0xFFFFB5A7)),
    listOf(Color(0xFF78A2FF), Color(0xFFC7B1FF)),
)

@Composable
fun EffectsScreen(
    vm: GlowViewModel,
    state: GlowUiState,
    requestedTab: String? = null,
    onRequestedTabHandled: () -> Unit = {},
) {
    val role = state.effectRole
    val tabs = vm.catalog.tabsFor(role)
    var tab by rememberSaveable(role) { mutableStateOf(tabs.first().kind) }
    val currentTab = if (tabs.any { it.kind == tab }) tab else tabs.first().kind
    var query by rememberSaveable(role, currentTab) { mutableStateOf("") }
    var category by rememberSaveable(role, currentTab) { mutableStateOf("all") }

    LaunchedEffect(requestedTab, role) {
        if (requestedTab != null && tabs.any { it.kind == requestedTab }) {
            tab = requestedTab
            onRequestedTabHandled()
        }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(horizontal = 18.dp)
            .padding(top = 10.dp)
    ) {
        ScreenHeader("Эффекты", "Узоры, классика и микрофонные режимы. Выберите устройство и запустите.")
        Spacer(Modifier.height(12.dp))
        Segmented(
            labels = listOf("Гирлянда", "Лента"),
            selectedIndex = if (role == GlowRole.GARLAND) 0 else 1,
            onSelect = { vm.setEffectRole(if (it == 0) GlowRole.GARLAND else GlowRole.STRIP) },
        )
        Spacer(Modifier.height(8.dp))
        Segmented(
            labels = tabs.map { it.label + " " + it.count },
            selectedIndex = tabs.indexOfFirst { it.kind == currentTab },
            onSelect = { tab = tabs[it].kind },
        )
        Spacer(Modifier.height(9.dp))
        when (currentTab) {
            "pattern" -> PatternTab(vm, state, role, query, { query = it }, category, { category = it }, Modifier.weight(1f))
            "classic" -> ClassicTab(vm, state, role, query, { query = it }, Modifier.weight(1f))
            "mic" -> MicTab(vm, state, role, Modifier.weight(1f))
        }
    }
}

@Composable
private fun PatternTab(
    vm: GlowViewModel,
    state: GlowUiState,
    role: GlowRole,
    query: String,
    onQuery: (String) -> Unit,
    category: String,
    onCategory: (String) -> Unit,
    modifier: Modifier = Modifier,
) {
    Column(modifier.fillMaxWidth()) {
        SearchField(query, onQuery)
        Spacer(Modifier.height(7.dp))
        Row(
            modifier = Modifier.horizontalScroll(rememberScrollState()),
            horizontalArrangement = Arrangement.spacedBy(7.dp),
        ) {
            CategoryChip("Все", category == "all") { onCategory("all") }
            vm.catalog.patternCategories.forEach { (key, label) ->
                CategoryChip(label, category == key) { onCategory(key) }
            }
        }
        Spacer(Modifier.height(7.dp))
        val filtered = vm.catalog.patterns.filter { e ->
            (category == "all" || e.category == category) &&
                (query.isBlank() || e.displayName.contains(query.trim(), ignoreCase = true) || e.nameEn.contains(query.trim(), ignoreCase = true) || e.categoryRu.contains(query.trim(), ignoreCase = true))
        }
        Text(
            if (query.isBlank()) filtered.size.toString() + " узоров" else "Найдено: " + filtered.size,
            color = GlowColors.Muted,
            fontSize = 11.5.sp,
            modifier = Modifier.padding(horizontal = 4.dp, vertical = 2.dp),
        )
        EffectList(vm, state, role, filtered, Modifier.weight(1f))
    }
}

@Composable
private fun ClassicTab(
    vm: GlowViewModel,
    state: GlowUiState,
    role: GlowRole,
    query: String,
    onQuery: (String) -> Unit,
    modifier: Modifier = Modifier,
) {
    Column(modifier.fillMaxWidth()) {
        SearchField(query, onQuery)
        Spacer(Modifier.height(7.dp))
        val filtered = vm.catalog.classic.filter { e ->
            query.isBlank() || e.displayName.contains(query.trim(), ignoreCase = true) || e.nameEn.contains(query.trim(), ignoreCase = true)
        }
        Text(
            filtered.size.toString() + " классических эффектов",
            color = GlowColors.Muted,
            fontSize = 11.5.sp,
            modifier = Modifier.padding(horizontal = 4.dp, vertical = 2.dp),
        )
        EffectList(vm, state, role, filtered, Modifier.weight(1f))
    }
}

@Composable
private fun MicTab(vm: GlowViewModel, state: GlowUiState, role: GlowRole, modifier: Modifier = Modifier) {
    Column(modifier.fillMaxWidth()) {
        GlowCard(padding = 13.dp) {
            Text(
                "Звуковые режимы MELK-OA10. Чувствительность — это команда контроллеру, а не измеренный уровень голоса.",
                color = GlowColors.TextSoft,
                fontSize = 12.sp,
                lineHeight = 16.sp,
            )
            Spacer(Modifier.height(4.dp))
            CommitSlider(
                "Чувствительность микрофона гирлянды",
                value = state.micSensitivity,
                range = 0..100,
                suffix = "%",
            ) { vm.setMicSensitivity(it) }
        }
        Spacer(Modifier.height(8.dp))
        EffectList(vm, state, role, vm.catalog.mic, Modifier.weight(1f))
    }
}

@Composable
private fun SearchField(value: String, onChange: (String) -> Unit) {
    OutlinedTextField(
        value = value,
        onValueChange = onChange,
        placeholder = { Text("Поиск…", color = GlowColors.Muted) },
        leadingIcon = { Icon(Icons.Filled.Search, contentDescription = null, tint = GlowColors.Muted, modifier = Modifier.size(19.dp)) },
        singleLine = true,
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(14.dp),
        colors = OutlinedTextFieldDefaults.colors(
            focusedBorderColor = GlowColors.Accent,
            unfocusedBorderColor = GlowColors.Border,
            focusedContainerColor = GlowColors.Surface,
            unfocusedContainerColor = GlowColors.Surface,
            cursorColor = GlowColors.Accent,
            focusedTextColor = GlowColors.Text,
            unfocusedTextColor = GlowColors.Text,
        ),
    )
}

@Composable
private fun CategoryChip(label: String, selected: Boolean, onClick: () -> Unit) {
    Surface(
        shape = RoundedCornerShape(50),
        color = if (selected) GlowColors.Accent.copy(alpha = 0.18f) else GlowColors.Surface2,
        border = BorderStroke(1.dp, if (selected) GlowColors.Accent.copy(alpha = 0.48f) else GlowColors.Border),
        modifier = Modifier.clickable(onClick = onClick),
    ) {
        Text(
            label,
            color = if (selected) GlowColors.AccentHi else GlowColors.TextSoft,
            fontSize = 11.5.sp,
            fontWeight = if (selected) FontWeight.SemiBold else FontWeight.Normal,
            modifier = Modifier.padding(horizontal = 11.dp, vertical = 6.dp),
        )
    }
}

@Composable
private fun EffectList(
    vm: GlowViewModel,
    state: GlowUiState,
    role: GlowRole,
    effects: List<GlowEffect>,
    modifier: Modifier = Modifier,
) {
    if (effects.isEmpty()) {
        Box(modifier.fillMaxWidth().padding(top = 24.dp), contentAlignment = Alignment.TopCenter) {
            Text("Ничего не найдено. Измените запрос или категорию.", color = GlowColors.Muted, fontSize = 13.sp)
        }
        return
    }
    val activeKey = state.activeEffect[role]
    LazyColumn(
        modifier = modifier.fillMaxWidth(),
        contentPadding = PaddingValues(top = 5.dp, bottom = 26.dp),
        verticalArrangement = Arrangement.spacedBy(7.dp),
    ) {
        items(effects, key = { it.key }) { effect ->
            EffectRow(effect, activeKey == effect.key) { vm.chooseEffect(effect) }
        }
    }
}

@Composable
private fun EffectRow(effect: GlowEffect, active: Boolean, onClick: () -> Unit) {
    val gradient = EFFECT_GRADIENTS[((effect.id * 31 + effect.kind.hashCode()) and 0x7fffffff) % EFFECT_GRADIENTS.size]
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(14.dp))
            .background(if (active) GlowColors.Surface3 else GlowColors.Surface2)
            .border(1.dp, if (active) GlowColors.Accent.copy(alpha = 0.45f) else GlowColors.Border, RoundedCornerShape(14.dp))
            .clickable(onClick = onClick)
            .padding(horizontal = 11.dp, vertical = 9.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(
            Modifier
                .size(33.dp)
                .clip(RoundedCornerShape(10.dp))
                .background(Brush.linearGradient(gradient))
        )
        Spacer(Modifier.width(10.dp))
        Column(Modifier.weight(1f)) {
            Text(effect.displayName, color = GlowColors.Text, fontSize = 14.sp, fontWeight = FontWeight.Medium, maxLines = 1, overflow = TextOverflow.Ellipsis)
            Text(effect.categoryRu + " · ID " + effect.id, color = GlowColors.Muted, fontSize = 10.5.sp)
        }
        if (active) {
            Tag("ИГРАЕТ", GlowColors.Success)
        } else {
            Text(effect.id.toString().padStart(3, '0'), color = GlowColors.Muted2, fontSize = 11.sp)
        }
    }
}

@Composable
private fun Surface(
    shape: RoundedCornerShape,
    color: Color,
    modifier: Modifier = Modifier,
    border: BorderStroke? = null,
    content: @Composable () -> Unit,
) {
    androidx.compose.material3.Surface(shape = shape, color = color, modifier = modifier, border = border) { content() }
}
