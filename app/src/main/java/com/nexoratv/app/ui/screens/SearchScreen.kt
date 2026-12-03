package com.nexoratv.app.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextFieldDefaults
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.nexoratv.app.ui.Tile
import com.nexoratv.app.ui.components.EmptyState
import com.nexoratv.app.ui.components.MediaTile
import com.nexoratv.app.ui.theme.Accent
import com.nexoratv.app.ui.theme.LayoutInfo
import com.nexoratv.app.ui.theme.Surface1
import com.nexoratv.app.ui.theme.TextDim
import com.nexoratv.app.ui.theme.TextPrimary

@Composable
fun SearchScreen(
    layout: LayoutInfo,
    query: String,
    results: List<Tile>,
    onQueryChange: (String) -> Unit,
    onOpen: (Tile) -> Unit,
) {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(horizontal = layout.horizontalPadding.dp),
    ) {
        Spacer(Modifier.height(24.dp))
        Text("Buscar", style = MaterialTheme.typography.displaySmall, color = TextPrimary)
        Spacer(Modifier.height(12.dp))
        OutlinedTextField(
            value = query,
            onValueChange = onQueryChange,
            label = { Text("Titulo, genero o persona") },
            singleLine = true,
            colors = TextFieldDefaults.colors(
                focusedContainerColor = Surface1,
                unfocusedContainerColor = Surface1,
                focusedTextColor = TextPrimary,
                unfocusedTextColor = TextPrimary,
                focusedIndicatorColor = Accent,
                cursorColor = Accent,
            ),
            modifier = Modifier.fillMaxWidth(),
        )
        Spacer(Modifier.height(16.dp))
        when {
            query.trim().length < 3 -> EmptyState("Escribe al menos 3 letras")
            results.isEmpty() -> EmptyState("Sin resultados")
            else -> LazyVerticalGrid(
                columns = GridCells.Fixed(layout.gridColumns),
                verticalArrangement = Arrangement.spacedBy(12.dp),
                horizontalArrangement = Arrangement.spacedBy(12.dp),
                contentPadding = PaddingValues(bottom = 32.dp),
                modifier = Modifier.fillMaxSize(),
            ) {
                items(results, key = { it.id }) { tile ->
                    MediaTile(tile = tile, onOpen = onOpen)
                }
            }
        }
    }
}
