package com.bundestip.app

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.lifecycle.viewmodel.compose.viewModel

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { BundesTipTheme { BundesTipApp() } }
    }
}

@Composable
fun BundesTipApp(vm: MainViewModel = viewModel()) {
    val list by vm.list.collectAsState()
    val detail by vm.detail.collectAsState()
    val d = detail
    if (d == null) {
        FixtureListScreen(state = list, onOpen = vm::open, onRetry = vm::refresh)
    } else {
        BackHandler { vm.close() }
        FixtureDetailScreen(state = d, onBack = vm::close)
    }
}
