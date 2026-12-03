package com.nexoratv.app.ui

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.nexoratv.app.BuildConfig
import com.nexoratv.app.ui.components.BottomBar
import com.nexoratv.app.ui.components.SideRail
import com.nexoratv.app.ui.player.PlayerActivity
import com.nexoratv.app.ui.screens.*
import com.nexoratv.app.ui.theme.Bg
import com.nexoratv.app.ui.theme.NexoraTheme
import com.nexoratv.app.ui.theme.rememberLayout

@Composable
fun AppRoot(vm: AppViewModel) {
    val state by vm.state.collectAsStateWithLifecycle()
    val layout = rememberLayout()
    val context = LocalContext.current

    LaunchedEffect(state.playback) {
        val target = state.playback ?: return@LaunchedEffect
        context.startActivity(PlayerActivity.intent(context, target.url, target.headers))
        vm.consumePlayback()
    }

    BackHandler(enabled = state.screen != Screen.SETUP) { vm.back() }

    NexoraTheme {
        Box(
            modifier = Modifier
                .fillMaxSize()
                .background(Bg)
                .safeDrawingPadding(),
        ) {
            if (state.screen == Screen.SETUP) {
                SetupScreen(
                    serverUrl = state.serverUrl,
                    busy = state.busy,
                    status = state.setupStatus,
                    error = state.error,
                    errorDetail = state.errorDetail,
                    onUrlChange = vm::onServerUrlChange,
                    onConnect = vm::connect,
                )
            } else {
                Row(Modifier.fillMaxSize()) {
                    if (layout.useRail) {
                        SideRail(
                            sections = Section.entries,
                            selected = if (state.screen == Screen.HOME) state.section else null,
                            width = layout.railWidth.dp,
                            onSelect = vm::selectSection,
                            onSearch = vm::goSearch,
                            onSettings = vm::goSettings,
                        )
                    }
                    Column(Modifier.weight(1f).fillMaxHeight()) {
                        Box(Modifier.weight(1f)) {
                            when (state.screen) {
                                Screen.DETAIL -> state.detail?.let { tile ->
                                    DetailScreen(
                                        layout = layout,
                                        tile = tile,
                                        loadingDetail = state.detailLoading,
                                        episodes = state.detailEpisodes,
                                        seasons = state.detailSeasons,
                                        selectedSeason = state.selectedSeason,
                                        epg = state.epg,
                                        onSelectSeason = vm::selectSeason,
                                        onPlay = { vm.requestPlay(tile) },
                                        onPlayEpisode = vm::requestPlayEpisode,
                                        onBack = vm::back,
                                    )
                                } ?: Unit
                                Screen.SEARCH -> SearchScreen(
                                    layout = layout,
                                    query = state.searchQuery,
                                    results = state.searchResults,
                                    onQueryChange = vm::onSearchChange,
                                    onOpen = { vm.openDetail(it) },
                                )
                                Screen.SETTINGS -> SettingsScreen(
                                    layout = layout,
                                    savedBase = state.savedBase,
                                    hasPin = state.hasPin,
                                    versionName = BuildConfig.VERSION_NAME,
                                    onServerUrlChange = vm::onServerUrlChange,
                                    onReconnect = vm::connect,
                                    onSavePin = vm::savePin,
                                    onRemovePin = vm::removePin,
                                    onSignOut = vm::signOut,
                                )
                                else -> HomeScreen(
                                    layout = layout,
                                    section = state.section,
                                    categories = state.categories,
                                    categoryIndex = state.categoryIndex,
                                    tiles = state.tiles,
                                    loading = state.loading,
                                    loadingMore = state.loadingMore,
                                    hasMore = state.hasMore,
                                    error = state.error,
                                    errorDetail = state.errorDetail,
                                    onSelectCategory = vm::selectCategory,
                                    onOpen = { vm.openDetail(it) },
                                    onRetry = vm::reload,
                                    onLoadMore = vm::loadMore,
                                )
                            }
                        }
                        if (!layout.useRail) {
                            BottomBar(
                                sections = Section.entries,
                                selected = if (state.screen == Screen.HOME) state.section else null,
                                onSelect = vm::selectSection,
                                onSearch = vm::goSearch,
                                onSettings = vm::goSettings,
                            )
                        }
                    }
                }
            }

            if (state.pinRequired) {
                PinDialog(
                    error = state.pinError,
                    onSubmit = vm::submitPin,
                    onCancel = vm::cancelPin,
                )
            }
        }
    }
}
