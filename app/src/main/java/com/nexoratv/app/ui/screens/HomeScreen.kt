package com.nexoratv.app.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.nexoratv.app.data.Category
import com.nexoratv.app.ui.Section
import com.nexoratv.app.ui.Tile
import com.nexoratv.app.ui.components.CategoryChips
import com.nexoratv.app.ui.components.EmptyState
import com.nexoratv.app.ui.components.ErrorState
import com.nexoratv.app.ui.components.LoadingState
import com.nexoratv.app.ui.components.MediaTile
import com.nexoratv.app.ui.theme.LayoutInfo
import com.nexoratv.app.ui.theme.TextDim
import com.nexoratv.app.ui.theme.TextPrimary

@Composable
fun HomeScreen(
    layout: LayoutInfo,
    section: Section,
    categories: List<Category>,
    categoryIndex: Int,
    tiles: List<Tile>,
    loading: Boolean,
    error: String?,
    errorDetail: String,
    onSelectCategory: (Int) -> Unit,
    onOpen: (Tile) -> Unit,
    onRetry: () -> Unit,
) {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(horizontal = layout.horizontalPadding.dp),
    ) {
        Spacer(Modifier.height(24.dp))
        Text(section.label, style = MaterialTheme.typography.displaySmall, color = TextPrimary)
        Text(
            text = if (section.isLive) "Canales en directo" else "Catalogo a la carta",
            style = MaterialTheme.typography.bodyMedium,
            color = TextDim,
        )
        if (categories.isNotEmpty()) {
            Spacer(Modifier.height(12.dp))
            CategoryChips(categories = categories, selectedIndex = categoryIndex, onSelect = onSelectCategory)
        }
        Spacer(Modifier.height(12.dp))
        when {
            loading && tiles.isEmpty() -> LoadingState()
            error != null -> ErrorState(error, errorDetail, onRetry)
            tiles.isEmpty() -> EmptyState("Todavia no hay contenido en esta seccion")
            else -> LazyVerticalGrid(
                columns = GridCells.Fixed(layout.gridColumns),
                verticalArrangement = Arrangement.spacedBy(12.dp),
                horizontalArrangement = Arrangement.spacedBy(12.dp),
                contentPadding = PaddingValues(bottom = 32.dp),
                modifier = Modifier.fillMaxSize(),
            ) {
                items(tiles, key = { it.id }) { tile ->
                    MediaTile(tile = tile, onOpen = onOpen)
                }
            }
        }
    }
}
