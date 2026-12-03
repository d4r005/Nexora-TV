package com.nexoratv.app.ui.theme

import android.content.Context
import android.content.pm.PackageManager
import android.content.res.Configuration
import android.app.UiModeManager
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.platform.LocalContext

enum class LayoutKind { TV, TABLET, PHONE }

data class LayoutInfo(
    val kind: LayoutKind,
    val isLandscape: Boolean,
    val gridColumns: Int,
    val railWidth: Int,
    val horizontalPadding: Int,
) {
    val useRail: Boolean get() = kind != LayoutKind.PHONE || isLandscape
}

@Composable
fun rememberLayout(): LayoutInfo {
    val context = LocalContext.current
    val configuration = LocalConfiguration.current
    val isTv = remember(context) { context.isTelevision() }
    val widthDp = configuration.screenWidthDp
    val landscape = configuration.orientation == Configuration.ORIENTATION_LANDSCAPE

    val kind = when {
        isTv -> LayoutKind.TV
        widthDp >= 720 -> LayoutKind.TABLET
        else -> LayoutKind.PHONE
    }

    val columns = when (kind) {
        LayoutKind.TV -> 6
        LayoutKind.TABLET -> if (landscape) 5 else 4
        LayoutKind.PHONE -> if (landscape) 4 else 2
    }

    return LayoutInfo(
        kind = kind,
        isLandscape = landscape,
        gridColumns = columns,
        railWidth = if (kind == LayoutKind.TV) 268 else 220,
        horizontalPadding = if (kind == LayoutKind.PHONE) 16 else 32,
    )
}

fun Context.isTelevision(): Boolean {
    val uiMode = getSystemService(Context.UI_MODE_SERVICE) as? UiModeManager
    val tvMode = uiMode?.currentModeType == Configuration.UI_MODE_TYPE_TELEVISION
    return tvMode || packageManager.hasSystemFeature(PackageManager.FEATURE_LEANBACK)
}
