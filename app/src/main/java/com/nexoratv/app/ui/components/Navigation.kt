package com.nexoratv.app.ui.components

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.focusable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.focus.onFocusChanged
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.nexoratv.app.data.Category
import com.nexoratv.app.ui.Section
import com.nexoratv.app.ui.theme.BrandGradient
import com.nexoratv.app.ui.theme.Surface2
import com.nexoratv.app.ui.theme.Surface3
import com.nexoratv.app.ui.theme.TextDim
import com.nexoratv.app.ui.theme.TextPrimary

@Composable
private fun NavItem(
    label: String,
    icon: ImageVector?,
    selected: Boolean,
    compact: Boolean,
    onClick: () -> Unit,
) {
    var focused by remember { mutableStateOf(false) }
    val shape = RoundedCornerShape(8.dp)
    Row(
        verticalAlignment = Alignment.CenterVertically,
        modifier = Modifier
            .fillMaxWidth()
            .padding(vertical = 2.dp)
            .onFocusChanged { focused = it.isFocused }
            .focusable()
            .clip(shape)
            .background(
                when {
                    focused -> Surface3
                    selected -> Surface2
                    else -> androidx.compose.ui.graphics.Color.Transparent
                }
            )
            .clickable { onClick() }
            .padding(horizontal = 10.dp, vertical = 12.dp),
    ) {
        Box(
            Modifier
                .width(4.dp)
                .height(22.dp)
                .clip(RoundedCornerShape(2.dp))
                .background(if (selected || focused) BrandGradient else androidx.compose.ui.graphics.SolidColor(androidx.compose.ui.graphics.Color.Transparent)),
        )
        Spacer(Modifier.width(10.dp))
        if (icon != null) {
            Icon(icon, contentDescription = null, tint = if (selected) TextPrimary else TextDim)
            Spacer(Modifier.width(10.dp))
        }
        Text(
            text = label,
            style = if (compact) MaterialTheme.typography.bodyMedium else MaterialTheme.typography.titleMedium,
            color = if (selected || focused) TextPrimary else TextDim,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
    }
}

@Composable
fun SideRail(
    sections: List<Section>,
    selected: Section?,
    width: Dp,
    onSelect: (Section) -> Unit,
    onSearch: () -> Unit,
    onSettings: () -> Unit,
    modifier: Modifier = Modifier,
) {
    Column(
        modifier = modifier
            .width(width)
            .fillMaxHeight()
            .background(com.nexoratv.app.ui.theme.Bg)
            .padding(horizontal = 14.dp, vertical = 20.dp),
    ) {
        NexoraMark(
            width = width - 48.dp,
            modifier = Modifier.padding(start = 8.dp, top = 4.dp, bottom = 10.dp),
        )
        BrandDivider(modifier = Modifier.padding(horizontal = 8.dp, vertical = 8.dp))
        Spacer(Modifier.height(10.dp))
        sections.forEach { section ->
            NavItem(
                label = section.label,
                icon = null,
                selected = selected == section,
                compact = false,
                onClick = { onSelect(section) },
            )
        }
        Spacer(Modifier.weight(1f))
        NavItem("Buscar", Icons.Filled.Search, false, false, onSearch)
        NavItem("Ajustes", Icons.Filled.Settings, false, false, onSettings)
    }
}

@Composable
fun BottomBar(
    sections: List<Section>,
    selected: Section?,
    onSelect: (Section) -> Unit,
    onSearch: () -> Unit,
    onSettings: () -> Unit,
) {
    LazyRow(
        modifier = Modifier
            .fillMaxWidth()
            .background(com.nexoratv.app.ui.theme.Surface1),
        contentPadding = PaddingValues(horizontal = 8.dp, vertical = 6.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        itemsIndexed(sections) { _, section ->
            Box(Modifier.width(112.dp)) {
                NavItem(section.label, null, selected == section, true) { onSelect(section) }
            }
        }
        item { Box(Modifier.width(112.dp)) { NavItem("Buscar", Icons.Filled.Search, false, true, onSearch) } }
        item { Box(Modifier.width(112.dp)) { NavItem("Ajustes", Icons.Filled.Settings, false, true, onSettings) } }
    }
}

@Composable
fun CategoryChips(
    categories: List<Category>,
    selectedIndex: Int,
    onSelect: (Int) -> Unit,
) {
    if (categories.isEmpty()) return
    LazyRow(
        horizontalArrangement = Arrangement.spacedBy(8.dp),
        contentPadding = PaddingValues(vertical = 4.dp),
    ) {
        itemsIndexed(categories) { index, category ->
            var focused by remember { mutableStateOf(false) }
            val active = index == selectedIndex
            Text(
                text = category.name,
                style = MaterialTheme.typography.bodyLarge,
                color = if (active || focused) TextPrimary else TextDim,
                maxLines = 1,
                modifier = Modifier
                    .onFocusChanged { focused = it.isFocused }
                    .focusable()
                    .clip(RoundedCornerShape(20.dp))
                    .background(if (active) BrandGradient else androidx.compose.ui.graphics.SolidColor(if (focused) Surface3 else Surface2))
                    .clickable { onSelect(index) }
                    .padding(horizontal = 16.dp, vertical = 8.dp),
            )
        }
    }
}
