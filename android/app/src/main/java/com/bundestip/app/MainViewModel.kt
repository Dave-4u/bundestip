package com.bundestip.app

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

sealed interface ListState {
    data object Loading : ListState
    data class Error(val message: String) : ListState
    data class Loaded(val predictions: List<Prediction>, val models: List<ModelInfo>) : ListState
}

sealed interface DetailState {
    data object Loading : DetailState
    data class Error(val message: String) : DetailState
    data class Loaded(val detail: FixtureDetail) : DetailState
}

class MainViewModel(private val repo: PredictionRepository = PredictionRepository(BuildConfig.BACKEND_URL)) : ViewModel() {
    private val _list = MutableStateFlow<ListState>(ListState.Loading)
    val list: StateFlow<ListState> = _list
    private val _detail = MutableStateFlow<DetailState?>(null)
    val detail: StateFlow<DetailState?> = _detail

    init { refresh() }

    fun refresh() {
        _list.value = ListState.Loading
        viewModelScope.launch {
            _list.value = try {
                withContext(Dispatchers.IO) { ListState.Loaded(repo.predictions(), repo.models()) }
            } catch (e: Exception) {
                ListState.Error("Could not reach the BundesTip server. Check that it is running and try again.")
            }
        }
    }

    fun open(id: Int) {
        _detail.value = DetailState.Loading
        viewModelScope.launch {
            _detail.value = try {
                withContext(Dispatchers.IO) { DetailState.Loaded(repo.detail(id)) }
            } catch (e: Exception) {
                DetailState.Error("Could not load this match. Try again.")
            }
        }
    }

    fun close() { _detail.value = null }
}
