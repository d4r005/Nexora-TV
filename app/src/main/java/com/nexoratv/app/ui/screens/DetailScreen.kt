package com.nexoratv.app.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.focusable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.unit.dp
import coil.compose.AsyncImage
import com.nexoratv.app.ui.Tile
import com.nexoratv.app.ui.theme.BrandGradient
import com.nexoratv.app.ui.theme.LayoutInfo
import com.nexoratv.app.ui.theme.Surface1
import com.nexoratv.app.ui.theme.Surface2
import com.nexoratv.app.ui.theme.TextDim
import com.nexoratv.app.ui.theme.TextPrimary

@Composable
fun DetailScreen(
    layout: LayoutInfo,
    tile: Tile,
    onPlay: () -> Unit,
    onBack: () -> Unit,
) {
    val wide = layout.kind != com.nexoratv.app.ui.theme.LayoutKind.PHONE || layout.isLandscape
    Row(
        modifier = Modifier
            .fillMaxSize()
            .padding(layout.horizontalPadding.dp),
        horizontalArrangement = Arrangement.spacedBy(28.dp),
    ) {
        AsyncImage(
            model = tile.image,
            contentDescription = tile.title,
            contentScale = ContentScale.Crop,
            modifier = Modifier
                .width(if (wide) 320.dp else 160.dp)
                .aspectRatio(2f / 3f)
                .clip(RoundedCornerShape(12.dp))
                .background(Surface1)
                .align(Alignment.CenterVertically),
        )
        Column(
            modifier = Modifier
                .weight(1f)
                .align(Alignment.CenterVertically),
        ) {
            Text(tile.title, style = MaterialTheme.typography.displaySmall, color = TextPrimary)
            if (tile.subtitle.isNotBlank()) {
                Spacer(Modifier.height(8.dp))
                Text(tile.subtitle, style = MaterialTheme.typography.bodyLarge, color = TextDim)
            }
            Spacer(Modifier.height(20.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                ActionButton(label = if (tile.isLive) "Ver en vivo" else "Reproducir", primary = true, onClick = onPlay)
                ActionButton(label = "Volver", primary = false, onClick = onBack)
            }
        }
    }
}

@Composable
private fun ActionButton(label: String, primary: Boolean, onClick: () -> Unit) {
    Text(
        text = label,
        style = MaterialTheme.typography.titleMedium,
        color = TextPrimary,
        modifier = Modifier
            .clip(RoundedCornerShape(8.dp))
            .background(if (primary) BrandGradient else androidx.compose.ui.graphics.SolidColor(Surface2))
            .focusable()
            .clickable { onClick() }
            .padding(horizontal = 26.dp, vertical = 14.dp),
    )
}
