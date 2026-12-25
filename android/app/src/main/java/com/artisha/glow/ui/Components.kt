package com.artisha.glow.ui

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Slider
import androidx.compose.material3.SliderDefaults
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlin.math.roundToInt

@Composable
fun GlowCard(
    modifier: Modifier = Modifier,
    background: Color = GlowColors.Surface,
    borderColor: Color = GlowColors.Border,
    padding: Dp = 16.dp,
    content: @Composable ColumnScope.() -> Unit,
) {
    Surface(
        modifier = modifier.fillMaxWidth(),
        shape = RoundedCornerShape(20.dp),
        color = background,
        border = BorderStroke(1.dp, borderColor),
    ) {
        Column(modifier = Modifier.padding(padding), content = content)
    }
}

@Composable
fun ScreenHeader(title: String, subtitle: String, modifier: Modifier = Modifier) {
    Column(modifier = modifier.fillMaxWidth()) {
        Text(title, style = MaterialTheme.typography.displaySmall, color = GlowColors.Text)
        Spacer(Modifier.height(6.dp))
        Text(subtitle, style = MaterialTheme.typography.bodyMedium, color = GlowColors.TextSoft)
    }
}

@Composable
fun Tag(text: String, color: Color = GlowColors.Accent, modifier: Modifier = Modifier) {
    Surface(
        modifier = modifier,
        shape = RoundedCornerShape(50),
        color = color.copy(alpha = 0.14f),
    ) {
        Text(
            text,
            color = color,
            fontSize = 11.sp,
            fontWeight = FontWeight.SemiBold,
            modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp),
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
    }
}

@Composable
fun StatusDot(color: Color, size: Dp = 8.dp) {
    Box(Modifier.size(size).background(color, CircleShape))
}

@Composable
fun SectionKicker(text: String) {
    Text(
        text.uppercase(),
        color = GlowColors.Muted,
        fontSize = 10.sp,
        fontWeight = FontWeight.SemiBold,
        letterSpacing = 1.2.sp,
    )
}

@Composable
fun Segmented(
    labels: List<String>,
    selectedIndex: Int,
    onSelect: (Int) -> Unit,
    modifier: Modifier = Modifier,
) {
    Row(
        modifier = modifier
            .fillMaxWidth()
            .background(GlowColors.Surface2, RoundedCornerShape(14.dp))
            .padding(3.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        labels.forEachIndexed { index, label ->
            val selected = index == selectedIndex
            Box(
                modifier = Modifier
                    .weight(1f)
                    .clip(RoundedCornerShape(11.dp))
                    .background(if (selected) GlowColors.Surface3 else Color.Transparent)
                    .then(if (selected) Modifier.border(1.dp, GlowColors.BorderStrong, RoundedCornerShape(11.dp)) else Modifier)
                    .clickable { onSelect(index) }
                    .padding(vertical = 8.dp, horizontal = 3.dp),
                contentAlignment = Alignment.Center,
            ) {
                Text(
                    label,
                    color = if (selected) GlowColors.AccentHi else GlowColors.TextSoft,
                    fontSize = 13.sp,
                    fontWeight = if (selected) FontWeight.SemiBold else FontWeight.Medium,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
            }
        }
    }
}

/**
 * Слайдер, который отправляет команду только после отпускания пальца,
 * а не на каждый пиксель движения.
 */
@Composable
fun CommitSlider(
    label: String,
    value: Int,
    range: IntRange,
    suffix: String = "",
    enabled: Boolean = true,
    onCommit: (Int) -> Unit,
) {
    var dragging by remember { mutableStateOf(false) }
    var local by remember { mutableFloatStateOf(value.toFloat()) }
    LaunchedEffect(value, enabled) { if (!dragging) local = value.toFloat() }
    val clamped = local.coerceIn(range.first.toFloat(), range.last.toFloat())
    Column(Modifier.fillMaxWidth()) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(label, color = GlowColors.TextSoft, fontSize = 13.sp)
            Spacer(Modifier.weight(1f))
            Text(
                local.roundToInt().toString() + suffix,
                color = if (enabled) GlowColors.AccentHi else GlowColors.Muted2,
                fontSize = 18.sp,
                fontWeight = FontWeight.SemiBold,
            )
        }
        Slider(
            value = clamped,
            onValueChange = { local = it; dragging = true },
            onValueChangeFinished = { dragging = false; onCommit(local.roundToInt()) },
            valueRange = range.first.toFloat()..range.last.toFloat(),
            enabled = enabled,
            colors = SliderDefaults.colors(
                thumbColor = GlowColors.Accent,
                activeTrackColor = GlowColors.Accent,
                inactiveTrackColor = GlowColors.Surface3,
                disabledThumbColor = GlowColors.Muted2,
                disabledActiveTrackColor = GlowColors.Border,
                disabledInactiveTrackColor = GlowColors.Surface2,
            ),
        )
        Spacer(Modifier.height(2.dp))
    }
}

@Composable
fun VoiceMeter(
    level: Int,
    peak: Int,
    thresholdPercent: Float,
    modifier: Modifier = Modifier,
) {
    Canvas(modifier.fillMaxWidth().height(44.dp)) {
        val gap = 3.dp.toPx()
        val n = 48
        val segW = ((size.width - gap * (n - 1)) / n).coerceAtLeast(1f)
        val segH = (size.height - 12.dp.toPx()).coerceAtLeast(8.dp.toPx())
        val y = (size.height - segH) / 2f
        for (i in 0 until n) {
            val f = i / (n - 1f)
            val active = level > 0 && f * 100f <= level + 0.1f
            val col = when {
                !active -> Color(0xFF183B55)
                f >= 0.92f -> GlowColors.Danger
                f >= 0.78f -> GlowColors.Warning
                else -> GlowColors.Accent
            }
            drawRoundRect(
                color = col,
                topLeft = Offset(i * (segW + gap), y),
                size = Size(segW, segH),
                cornerRadius = CornerRadius(2.dp.toPx(), 2.dp.toPx()),
            )
        }
        if (peak > 0) {
            val i = (peak / 100f * (n - 1)).roundToInt().coerceIn(0, n - 1)
            drawRoundRect(
                color = GlowColors.Text,
                topLeft = Offset(i * (segW + gap) - 1.dp.toPx(), y - 3.dp.toPx()),
                size = Size(segW + 2.dp.toPx(), segH + 6.dp.toPx()),
                cornerRadius = CornerRadius(2.dp.toPx(), 2.dp.toPx()),
            )
        }
        val tx = thresholdPercent / 100f * size.width
        drawLine(
            color = GlowColors.AccentHi,
            start = Offset(tx, 2.dp.toPx()),
            end = Offset(tx, size.height),
            strokeWidth = 1.5.dp.toPx(),
        )
        drawCircle(GlowColors.AccentHi, radius = 2.3.dp.toPx(), center = Offset(tx, 3.dp.toPx()))
    }
}

@Composable
fun BulletLine(text: String, color: Color = GlowColors.TextSoft, modifier: Modifier = Modifier) {
    Row(modifier = modifier.fillMaxWidth().padding(top = 4.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        Text("•", color = GlowColors.Accent, fontSize = 14.sp)
        Text(text, color = color, fontSize = 12.5.sp, lineHeight = 17.sp)
    }
}
