package com.bundestip.app

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

val HomeColor = Color(0xFF1B5E20)
val DrawColor = Color(0xFF9E9E9E)
val AwayColor = Color(0xFF0D47A1)
val Accent = Color(0xFFD50000)

@Composable
fun BundesTipTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = lightColorScheme(
            primary = Color(0xFF212121),
            onPrimary = Color.White,
            secondary = Accent,
            background = Color(0xFFF5F5F5),
            surface = Color.White,
        ),
        content = content,
    )
}
