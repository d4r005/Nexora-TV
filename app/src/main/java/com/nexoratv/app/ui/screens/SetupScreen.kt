package com.nexoratv.app.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextFieldDefaults
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.nexoratv.app.ui.components.GradientButton
import com.nexoratv.app.ui.components.NexoraLogo
import com.nexoratv.app.ui.theme.Accent
import com.nexoratv.app.ui.theme.Surface1
import com.nexoratv.app.ui.theme.TextDim
import com.nexoratv.app.ui.theme.TextPrimary

@Composable
fun SetupScreen(
    serverUrl: String,
    busy: Boolean,
    status: String,
    error: String?,
    errorDetail: String,
    onUrlChange: (String) -> Unit,
    onConnect: () -> Unit,
) {
    // Con scroll: en un celular en horizontal el contenido no cabe y debe poder desplazarse.
    Box(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState()),
        contentAlignment = Alignment.Center,
    ) {
        Column(
            modifier = Modifier
                .widthIn(max = 720.dp)
                .padding(horizontal = 32.dp, vertical = 24.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            NexoraLogo(width = 320.dp)
            Spacer(Modifier.height(20.dp))
            Text(
                text = "Escribe la direccion de tu servidor de contenido",
                style = MaterialTheme.typography.bodyLarge,
                color = TextDim,
                textAlign = TextAlign.Center,
            )
            Spacer(Modifier.height(24.dp))
            OutlinedTextField(
                value = serverUrl,
                onValueChange = onUrlChange,
                label = { Text("https://api.tudominio.com/v1") },
                singleLine = true,
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Uri, imeAction = ImeAction.Done),
                colors = TextFieldDefaults.colors(
                    focusedContainerColor = Surface1,
                    unfocusedContainerColor = Surface1,
                    focusedTextColor = TextPrimary,
                    unfocusedTextColor = TextPrimary,
                    focusedIndicatorColor = Accent,
                    cursorColor = Accent,
                ),
                modifier = Modifier.widthIn(max = 620.dp).fillMaxWidth(),
            )
            Spacer(Modifier.height(18.dp))
            GradientButton(
                label = if (busy) "Conectando" else "Conectar",
                onClick = onConnect,
                enabled = !busy,
                busy = busy,
                modifier = Modifier.widthIn(max = 620.dp).fillMaxWidth(),
            )
            if (status.isNotBlank()) {
                Spacer(Modifier.height(16.dp))
                Text(status, style = MaterialTheme.typography.bodyMedium, color = TextDim, textAlign = TextAlign.Center)
            }
            if (error != null) {
                Spacer(Modifier.height(16.dp))
                Text(
                    text = error,
                    style = MaterialTheme.typography.titleMedium,
                    color = MaterialTheme.colorScheme.error,
                    textAlign = TextAlign.Center,
                )
                Spacer(Modifier.height(6.dp))
                Text(errorDetail, style = MaterialTheme.typography.bodyMedium, color = TextDim, textAlign = TextAlign.Center)
            }
            Spacer(Modifier.height(24.dp))
            Text(
                text = "La direccion queda guardada en el aparato. Puedes cambiarla despues en Ajustes.",
                style = MaterialTheme.typography.bodyMedium,
                color = TextDim,
                textAlign = TextAlign.Center,
            )
        }
    }
}
