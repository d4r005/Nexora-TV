package com.nexoratv.app.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

val Accent = Color(0xFFE51522)
val Bg = Color(0xFF0D0E12)
val Surface1 = Color(0xFF1A1C24)
val Surface2 = Color(0xFF292B35)
val Surface3 = Color(0xFF30313F)
val TextPrimary = Color(0xFFF0F0F2)
val TextDim = Color(0xFF9AA0AE)
val Live = Color(0xFFE51522)

private val Scheme = darkColorScheme(
    primary = Accent,
    onPrimary = Color.White,
    secondary = Surface3,
    onSecondary = TextPrimary,
    background = Bg,
    onBackground = TextPrimary,
    surface = Surface1,
    onSurface = TextPrimary,
    surfaceVariant = Surface2,
    onSurfaceVariant = TextDim,
    error = Color(0xFFFF6B6B),
)

private val AppTypography = Typography(
    displaySmall = TextStyle(fontSize = 34.sp, fontWeight = FontWeight.Bold, color = TextPrimary),
    titleLarge = TextStyle(fontSize = 24.sp, fontWeight = FontWeight.SemiBold, color = TextPrimary),
    titleMedium = TextStyle(fontSize = 18.sp, fontWeight = FontWeight.SemiBold, color = TextPrimary),
    bodyLarge = TextStyle(fontSize = 16.sp, color = TextPrimary),
    bodyMedium = TextStyle(fontSize = 14.sp, color = TextDim),
    labelSmall = TextStyle(fontSize = 11.sp, fontWeight = FontWeight.Bold, color = TextPrimary),
)

@Composable
fun NexoraTheme(content: @Composable () -> Unit) {
    // La app es siempre oscura: en una TV el tema claro deslumbra.
    isSystemInDarkTheme()
    MaterialTheme(colorScheme = Scheme, typography = AppTypography, content = content)
}
