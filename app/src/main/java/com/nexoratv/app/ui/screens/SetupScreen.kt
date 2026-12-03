package com.nexoratv.app.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextFieldDefaults
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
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
    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(horizontal = 32.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.Center,
    ) {
        Text("NEXORA TV", style = MaterialTheme.typography.displaySmall, color = TextPrimary)
        Spacer(Modifier.height(10.dp))
        Text(
            text = "Escribe la direccion de tu servidor de contenido",
            style = MaterialTheme.typography.bodyLarge,
            color = TextDim,
            textAlign = TextAlign.Center,
        )
        Spacer(Modifier.height(28.dp))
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
        Spacer(Modifier.height(20.dp))
        Button(
            onClick = onConnect,
            enabled = !busy,
            shape = RoundedCornerShape(8.dp),
            colors = ButtonDefaults.buttonColors(containerColor = Accent, contentColor = Color.White),
            modifier = Modifier.widthIn(max = 620.dp).fillMaxWidth(),
        ) {
            if (busy) {
                CircularProgressIndicator(color = Color.White, modifier = Modifier.size(18.dp), strokeWidth = 2.dp)
                Spacer(Modifier.width(10.dp))
            }
            Text(if (busy) "Conectando" else "Conectar", style = MaterialTheme.typography.titleMedium)
        }
        if (status.isNotBlank()) {
            Spacer(Modifier.height(16.dp))
            Text(status, style = MaterialTheme.typography.bodyMedium, color = TextDim, textAlign = TextAlign.Center)
        }
        if (error != null) {
            Spacer(Modifier.height(16.dp))
            Text(error, style = MaterialTheme.typography.titleMedium, color = MaterialTheme.colorScheme.error, textAlign = TextAlign.Center)
            Spacer(Modifier.height(6.dp))
            Text(errorDetail, style = MaterialTheme.typography.bodyMedium, color = TextDim, textAlign = TextAlign.Center)
        }
        Spacer(Modifier.height(28.dp))
        Text(
            text = "La direccion queda guardada en el aparato. Puedes cambiarla despues en Ajustes.",
            style = MaterialTheme.typography.bodyMedium,
            color = TextDim,
            textAlign = TextAlign.Center,
        )
    }
}
