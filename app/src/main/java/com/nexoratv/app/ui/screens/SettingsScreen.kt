package com.nexoratv.app.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.focusable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextFieldDefaults
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import com.nexoratv.app.ui.components.NexoraLogo
import com.nexoratv.app.ui.theme.Accent
import com.nexoratv.app.ui.theme.BrandGradient
import com.nexoratv.app.ui.theme.LayoutInfo
import com.nexoratv.app.ui.theme.Surface1
import com.nexoratv.app.ui.theme.Surface2
import com.nexoratv.app.ui.theme.TextDim
import com.nexoratv.app.ui.theme.TextPrimary

@Composable
fun SettingsScreen(
    layout: LayoutInfo,
    savedBase: String,
    hasPin: Boolean,
    versionName: String,
    onServerUrlChange: (String) -> Unit,
    onReconnect: () -> Unit,
    onSavePin: (String) -> Unit,
    onRemovePin: () -> Unit,
    onSignOut: () -> Unit,
) {
    var url by remember(savedBase) { mutableStateOf(savedBase) }
    var pin by remember { mutableStateOf("") }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(horizontal = layout.horizontalPadding.dp),
    ) {
        Spacer(Modifier.height(24.dp))
        Text("Ajustes", style = MaterialTheme.typography.displaySmall, color = TextPrimary)

        SectionTitle("Servidor")
        Text(savedBase, style = MaterialTheme.typography.bodyMedium, color = TextDim)
        Spacer(Modifier.height(8.dp))
        OutlinedTextField(
            value = url,
            onValueChange = { url = it.trim(); onServerUrlChange(it.trim()) },
            label = { Text("Direccion del servidor") },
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
        Spacer(Modifier.height(10.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            SettingsButton("Guardar y reconectar", primary = true, onClick = onReconnect)
            SettingsButton("Cerrar sesion", primary = false, onClick = onSignOut)
        }

        SectionTitle("Control parental")
        Text(
            text = if (hasPin) "PIN configurado. Se pedira al abrir contenido para adultos."
            else "Sin PIN. El contenido marcado como adulto se abre sin preguntar.",
            style = MaterialTheme.typography.bodyMedium,
            color = TextDim,
        )
        Spacer(Modifier.height(8.dp))
        OutlinedTextField(
            value = pin,
            onValueChange = { value -> pin = value.filter { it.isDigit() }.take(4) },
            label = { Text("PIN de 4 digitos") },
            singleLine = true,
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.NumberPassword),
            colors = TextFieldDefaults.colors(
                focusedContainerColor = Surface1,
                unfocusedContainerColor = Surface1,
                focusedTextColor = TextPrimary,
                unfocusedTextColor = TextPrimary,
                focusedIndicatorColor = Accent,
                cursorColor = Accent,
            ),
            modifier = Modifier.widthIn(max = 320.dp).fillMaxWidth(),
        )
        Spacer(Modifier.height(10.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            SettingsButton("Guardar PIN", primary = true, enabled = pin.length == 4) {
                onSavePin(pin)
                pin = ""
            }
            if (hasPin) SettingsButton("Quitar PIN", primary = false, onClick = onRemovePin)
        }

        SectionTitle("Acerca de")
        NexoraLogo(width = 240.dp)
        Spacer(Modifier.height(12.dp))
        Text("Nexora TV $versionName", style = MaterialTheme.typography.bodyLarge, color = TextPrimary)
        Text(
            text = "Cliente propio. El catalogo lo sirve tu backend, definido en CONTRATO_API.md.",
            style = MaterialTheme.typography.bodyMedium,
            color = TextDim,
        )
        Spacer(Modifier.height(40.dp))
    }
}

@Composable
private fun SectionTitle(text: String) {
    Spacer(Modifier.height(28.dp))
    Text(text, style = MaterialTheme.typography.titleLarge, color = TextPrimary)
    Spacer(Modifier.height(8.dp))
}

@Composable
private fun SettingsButton(
    label: String,
    primary: Boolean,
    enabled: Boolean = true,
    onClick: () -> Unit,
) {
    Text(
        text = label,
        style = MaterialTheme.typography.bodyLarge,
        color = if (enabled) TextPrimary else TextDim,
        modifier = Modifier
            .clip(RoundedCornerShape(8.dp))
            .background(if (primary && enabled) BrandGradient else androidx.compose.ui.graphics.SolidColor(Surface2))
            .focusable(enabled)
            .clickable(enabled = enabled) { onClick() }
            .padding(horizontal = 18.dp, vertical = 12.dp),
    )
}
