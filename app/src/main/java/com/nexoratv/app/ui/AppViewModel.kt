package com.nexoratv.app.ui

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.nexoratv.app.data.*
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

enum class Screen { SETUP, HOME, DETAIL, SEARCH, SETTINGS, PARENTAL }

data class UiState(
    val screen: Screen = Screen.SETUP,
    val section: Section = Section.LIVE,
    val categories: List<Category> = emptyList(),
    val categoryIndex: Int = 0,
    val tiles: List<Tile> = emptyList(),
    val detail: Tile? = null,
    val loading: Boolean = false,
    val error: String? = null,
    val errorDetail: String = "",
    val searchQuery: String = "",
    val searchResults: List<Tile> = emptyList(),
    val savedBase: String = "",
    val serverUrl: String = "",
    val setupStatus: String = "",
    val busy: Boolean = false,
    val hasPin: Boolean = false,
    val adultUnlocked: Boolean = false,
    val pinRequired: Boolean = false,
    val pinError: String? = null,
    val pendingTile: Tile? = null,
    val playback: StreamTarget? = null,
)

class AppViewModel(app: Application) : AndroidViewModel(app) {

    private val config: AppConfig = AppConfig.load(app)
    private val store = SessionStore(app)
    private val api = ApiClient(config, store)
    private val repo = Repository(api, config)

    private val _state = MutableStateFlow(
        UiState(
            savedBase = api.base,
            serverUrl = api.base,
            hasPin = store.hasPin,
            adultUnlocked = store.adultUnlocked,
            screen = if (store.hasSession) Screen.HOME else Screen.SETUP,
        )
    )
    val state: StateFlow<UiState> = _state.asStateFlow()

    init {
        if (store.hasSession) reload()
    }

    // ------------------------------------------------------------- utilidades

    private fun update(block: (UiState) -> UiState) {
        _state.value = block(_state.value)
    }

    private fun fail(e: Throwable) {
        val message = when (e) {
            is ApiException -> e.message ?: "error ${e.code}"
            else -> e.message ?: "error inesperado"
        }
        update { it.copy(loading = false, busy = false, error = "No se pudo cargar", errorDetail = message) }
    }

    // ------------------------------------------------------------- sesion

    fun onServerUrlChange(value: String) = update { it.copy(serverUrl = value.trim()) }

    fun connect() {
        val url = _state.value.serverUrl.ifBlank { config.base }
        update { it.copy(busy = true, setupStatus = "Conectando con $url ...", error = null) }
        viewModelScope.launch {
            try {
                store.baseOverride = if (url == config.base) null else url
                api.login()
                update {
                    it.copy(
                        busy = false,
                        screen = Screen.HOME,
                        savedBase = api.base,
                        setupStatus = "",
                        hasPin = store.hasPin,
                    )
                }
                reload()
            } catch (e: Throwable) {
                val hint = if (config.isPlaceholderBase && store.baseOverride == null) {
                    "Estas usando la URL de ejemplo de config.json. Escribe la direccion de tu servidor."
                } else {
                    (e as? ApiException)?.message ?: e.message.orEmpty()
                }
                update { it.copy(busy = false, setupStatus = "", error = "Sin conexion", errorDetail = hint) }
            }
        }
    }

    fun signOut() {
        store.clearSession()
        update { it.copy(screen = Screen.SETUP, tiles = emptyList(), categories = emptyList(), error = null) }
    }

    // ------------------------------------------------------------- navegacion

    fun goHome() = update { it.copy(screen = Screen.HOME, detail = null) }

    fun goSearch() = update { it.copy(screen = Screen.SEARCH) }

    fun goSettings() = update { it.copy(screen = Screen.SETTINGS) }

    fun back() {
        when (_state.value.screen) {
            Screen.DETAIL, Screen.SEARCH, Screen.SETTINGS, Screen.PARENTAL ->
                update { it.copy(screen = Screen.HOME, pinRequired = false, pinError = null) }
            else -> Unit
        }
    }

    fun selectSection(section: Section) {
        if (_state.value.section == section && _state.value.screen == Screen.HOME) return
        update {
            it.copy(
                section = section,
                screen = Screen.HOME,
                categories = emptyList(),
                categoryIndex = 0,
                tiles = emptyList(),
                detail = null,
                error = null,
            )
        }
        reload()
    }

    fun selectCategory(index: Int) {
        update { it.copy(categoryIndex = index, tiles = emptyList(), error = null) }
        loadItems()
    }

    fun reload() {
        val current = _state.value
        update { it.copy(loading = true, error = null) }
        viewModelScope.launch {
            try {
                if (current.section.isLive) {
                    val categories = repo.categories(current.section.columnKey)
                    update {
                        it.copy(
                            categories = categories,
                            categoryIndex = it.categoryIndex.coerceIn(0, (categories.size - 1).coerceAtLeast(0)),
                        )
                    }
                }
                loadItems()
            } catch (e: Throwable) {
                fail(e)
            }
        }
    }

    private fun loadItems() {
        val current = _state.value
        update { it.copy(loading = true) }
        viewModelScope.launch {
            try {
                val tiles = if (current.section.isLive) {
                    val category = current.categories.getOrNull(current.categoryIndex)
                    if (category == null) emptyList() else repo.live(category.id).map { channel ->
                        Tile(
                            id = channel.id,
                            title = channel.name,
                            image = channel.image,
                            isLive = true,
                            locked = channel.locked,
                            playCode = channel.playCode,
                        )
                    }
                } else {
                    repo.vod(current.section.columnKey, 1, current.section.tag).map { item ->
                        Tile(
                            id = item.id,
                            title = item.name,
                            image = item.poster,
                            subtitle = listOf(item.year, item.codec).filter { s -> s.isNotBlank() }.joinToString(" · "),
                            locked = item.locked,
                        )
                    }
                }
                update { it.copy(loading = false, tiles = tiles, error = null) }
            } catch (e: Throwable) {
                fail(e)
            }
        }
    }

    fun openDetail(tile: Tile) = update { it.copy(screen = Screen.DETAIL, detail = tile) }

    // ------------------------------------------------------------- busqueda

    fun onSearchChange(value: String) {
        update { it.copy(searchQuery = value) }
        if (value.trim().length < 3) {
            update { it.copy(searchResults = emptyList()) }
            return
        }
        viewModelScope.launch {
            try {
                val results = repo.search(value.trim()).map { item ->
                    Tile(
                        id = item.id,
                        title = item.name,
                        image = item.poster,
                        subtitle = listOf(item.year, item.codec).filter { s -> s.isNotBlank() }.joinToString(" · "),
                        locked = item.locked,
                    )
                }
                update { it.copy(searchResults = results) }
            } catch (e: Throwable) {
                update { it.copy(searchResults = emptyList()) }
            }
        }
    }

    // ------------------------------------------------------------- reproduccion

    fun requestPlay(tile: Tile) {
        if (tile.locked && !_state.value.adultUnlocked) {
            update { it.copy(pinRequired = true, pinError = null, pendingTile = tile) }
            return
        }
        play(tile)
    }

    private fun play(tile: Tile) {
        update { it.copy(busy = true, error = null) }
        viewModelScope.launch {
            try {
                val target = if (tile.isLive) {
                    repo.playLive(
                        LiveChannel(
                            id = tile.id,
                            name = tile.title,
                            image = tile.image,
                            playCode = tile.playCode.ifBlank { tile.id },
                            locked = tile.locked,
                        )
                    )
                } else {
                    repo.playVod(
                        VodItem(
                            id = tile.id,
                            name = tile.title,
                            poster = tile.image,
                            year = "",
                            codec = "",
                            locked = tile.locked,
                        ),
                        _state.value.section.columnKey,
                    )
                }
                update { it.copy(busy = false, playback = target) }
            } catch (e: Throwable) {
                fail(e)
            }
        }
    }

    fun consumePlayback() = update { it.copy(playback = null) }

    // ------------------------------------------------------------- control parental

    fun submitPin(pin: String) {
        if (store.verifyPin(pin)) {
            store.adultUnlocked = true
            val pending = _state.value.pendingTile
            update {
                it.copy(
                    pinRequired = false,
                    pinError = null,
                    adultUnlocked = true,
                    pendingTile = null,
                )
            }
            if (pending != null) play(pending)
        } else {
            update {
                it.copy(pinError = "PIN incorrecto (${store.pinFails} intentos)")
            }
        }
    }

    fun cancelPin() = update { it.copy(pinRequired = false, pendingTile = null, pinError = null) }

    fun savePin(pin: String) {
        store.setPin(pin)
        update { it.copy(hasPin = true) }
    }

    fun removePin() {
        store.clearPin()
        store.adultUnlocked = true
        update { it.copy(hasPin = false, adultUnlocked = true) }
    }
}
