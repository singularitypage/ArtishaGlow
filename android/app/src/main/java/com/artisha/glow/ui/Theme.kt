package com.artisha.glow.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/** Палитра перенесена из Windows-версии: фон — точный #0B1D2F из референса. */
object GlowColors {
    val Bg = Color(0xFF0B1D2F)
    val Sidebar = Color(0xFF071A2C)
    val Surface = Color(0xFF10283E)
    val Surface2 = Color(0xFF15334D)
    val Surface3 = Color(0xFF1B3F5C)
    val Border = Color(0xFF21445E)
    val BorderStrong = Color(0xFF2C5B7A)
    val Text = Color(0xFFF2F8FC)
    val TextSoft = Color(0xFFC2D7E8)
    val Muted = Color(0xFF84A4C0)
    val Muted2 = Color(0xFF5E819D)
    val Accent = Color(0xFF63D7FF)
    val AccentHi = Color(0xFFA8ECFF)
    val AccentLo = Color(0xFF2CB6EF)
    val AccentDark = Color(0xFF05253A)
    val OnAccent = Color(0xFF042338)
    val Success = Color(0xFF55E0B3)
    val Warning = Color(0xFFFFD27D)
    val Danger = Color(0xFFFF8392)
    val Violet = Color(0xFF97B0FF)
    val Pink = Color(0xFFFF8DC5)
}

private val GlowColorScheme = darkColorScheme(
    primary = GlowColors.Accent,
    onPrimary = GlowColors.OnAccent,
    primaryContainer = GlowColors.AccentDark,
    onPrimaryContainer = GlowColors.AccentHi,
    secondary = GlowColors.Success,
    onSecondary = GlowColors.OnAccent,
    background = GlowColors.Bg,
    onBackground = GlowColors.Text,
    surface = GlowColors.Surface,
    onSurface = GlowColors.Text,
    surfaceVariant = GlowColors.Surface2,
    onSurfaceVariant = GlowColors.TextSoft,
    outline = GlowColors.BorderStrong,
    outlineVariant = GlowColors.Border,
    error = GlowColors.Danger,
    onError = GlowColors.OnAccent,
)

private val GlowTypography = Typography(
    displaySmall = TextStyle(fontSize = 30.sp, lineHeight = 36.sp, fontWeight = FontWeight.SemiBold, letterSpacing = (-0.5).sp),
    headlineMedium = TextStyle(fontSize = 24.sp, lineHeight = 30.sp, fontWeight = FontWeight.SemiBold),
    titleLarge = TextStyle(fontSize = 20.sp, lineHeight = 26.sp, fontWeight = FontWeight.SemiBold),
    titleMedium = TextStyle(fontSize = 16.sp, lineHeight = 22.sp, fontWeight = FontWeight.SemiBold),
    bodyLarge = TextStyle(fontSize = 15.sp, lineHeight = 21.sp),
    bodyMedium = TextStyle(fontSize = 13.5.sp, lineHeight = 19.sp),
    bodySmall = TextStyle(fontSize = 12.sp, lineHeight = 16.sp),
    labelLarge = TextStyle(fontSize = 14.sp, lineHeight = 18.sp, fontWeight = FontWeight.Medium),
    labelMedium = TextStyle(fontSize = 12.sp, lineHeight = 15.sp, fontWeight = FontWeight.Medium),
    labelSmall = TextStyle(fontSize = 11.sp, lineHeight = 14.sp, fontWeight = FontWeight.Medium),
)

@Composable
fun GlowTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = GlowColorScheme, typography = GlowTypography, content = content)
}

@Composable
fun GlowBackdrop(content: @Composable () -> Unit) {
    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(
                Brush.verticalGradient(
                    listOf(GlowColors.Bg, Color(0xFF0D2438), GlowColors.Bg)
                )
            )
    ) { content() }
}
