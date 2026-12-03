package com.nexoratv.app.ui.components

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.focusable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.focus.onFocusChanged
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.nexoratv.app.R
import com.nexoratv.app.ui.theme.BrandGradient
import com.nexoratv.app.ui.theme.BrandGradientSoft
import com.nexoratv.app.ui.theme.Surface2

/** Logo completo (marca + nombre). Mantiene la proporcion 1024 x 609. */
@Composable
fun NexoraLogo(width: Dp, modifier: Modifier = Modifier) {
    Image(
        painter = painterResource(R.drawable.logo_nexora),
        contentDescription = "Nexora TV",
        contentScale = ContentScale.Fit,
        modifier = modifier.width(width),
    )
}

/** Solo la marca: la N con el anillo. Mantiene la proporcion 714 x 318. */
@Composable
fun NexoraMark(width: Dp, modifier: Modifier = Modifier) {
    Image(
        painter = painterResource(R.drawable.logo_mark),
        contentDescription = "Nexora TV",
        contentScale = ContentScale.Fit,
        modifier = modifier.width(width),
    )
}

/** Boton con el degradado de la marca. */
@Composable
fun GradientButton(
    label: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    enabled: Boolean = true,
    busy: Boolean = false,
) {
    var focused by remember { mutableStateOf(false) }
    val shape = RoundedCornerShape(10.dp)
    Box(
        modifier = modifier
            .onFocusChanged { focused = it.isFocused }
            .focusable(enabled)
            .clip(shape)
            .background(if (enabled) BrandGradientSoft else SolidColor(Surface2))
            .border(
                width = 2.dp,
                brush = if (focused) SolidColor(Color.White.copy(alpha = 0.9f)) else SolidColor(Color.Transparent),
                shape = shape,
            )
            .clickable(enabled = enabled) { onClick() }
            .padding(horizontal = 24.dp, vertical = 14.dp),
        contentAlignment = Alignment.Center,
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            if (busy) {
                CircularProgressIndicator(color = Color.White, modifier = Modifier.size(18.dp), strokeWidth = 2.dp)
                Spacer(Modifier.width(10.dp))
            }
            Text(
                text = label,
                style = MaterialTheme.typography.titleMedium,
                color = if (enabled) Color.White else Color.White.copy(alpha = 0.5f),
            )
        }
    }
}

/** Linea fina con el degradado de la marca, para separar secciones. */
@Composable
fun BrandDivider(modifier: Modifier = Modifier) {
    Box(
        modifier
            .fillMaxWidth()
            .height(2.dp)
            .background(BrandGradient),
    )
}
