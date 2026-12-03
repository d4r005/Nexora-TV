package com.nexoratv.app.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

/*
 * Paleta tomada del logo de Nexora TV: magenta -> violeta -> azul -> cian
 * sobre un azul marino casi negro.
 */
val Magenta = Color(0xFFDF2CFB)
val Violet = Color(0xFF9910FA)
val Indigo = Color(0xFF4C08E7)
val Blue = Color(0xFF076FFB)
val Cyan = Color(0xFF0FCCFB)

/** Fondo. Coincide con el fondo del logo para que el arte se integre sin costuras. */
val Bg = Color(0xFF03031C)
val Surface1 = Color(0xFF0B0B24)
val Surface2 = Color(0xFF141436)
val Surface3 = Color(0xFF1E1E48)
val TileBg = Color(0xFF07071F)
val Scrim = Color(0xE6030316)

val TextPrimary = Color(0xFFF3F3FC)
val TextDim = Color(0xFF9C9CC8)

/** Color de marca para rellenos, focos y acentos. */
val Accent = Color(0xFF8B1CFA)
/** El rojo de "en vivo" se sustituye por el magenta de la marca. */
val Live = Magenta
val ErrorRed = Color(0xFFFF6B8A)

/** Degradado de marca en horizontal (magenta -> violeta -> azul -> cian). */
val BrandGradient = Brush.horizontalGradient(listOf(Magenta, Violet, Blue, Cyan))
val BrandGradientSoft = Brush.horizontalGradient(listOf(Magenta, Violet, Blue))
val BrandGradientVertical = Brush.verticalGradient(listOf(Violet, Blue))
/** Resplandor para halos y degradados de fondo. */
val BrandGlow = Brush.horizontalGradient(
    listOf(Magenta.copy(alpha = 0f), Violet.copy(alpha = 0.45f), Blue.copy(alpha = 0.45f), Cyan.copy(alpha = 0f)),
)

private val Scheme = darkColorScheme(
    primary = Accent,
    onPrimary = Color.White,
    secondary = Surface3,
    onSecondary = TextPrimary,
    tertiary = Cyan,
    onTertiary = Bg,
    background = Bg,
    onBackground = TextPrimary,
    surface = Surface1,
    onSurface = TextPrimary,
    surfaceVariant = Surface2,
    onSurfaceVariant = TextDim,
    error = ErrorRed,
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
