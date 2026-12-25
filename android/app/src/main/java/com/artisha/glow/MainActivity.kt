package com.artisha.glow

import android.Manifest
import android.bluetooth.BluetoothAdapter
import android.bluetooth.BluetoothManager
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AutoAwesome
import androidx.compose.material.icons.filled.Sensors
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material.icons.filled.Timer
import androidx.compose.material.icons.filled.Tune
import androidx.compose.material3.Icon
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import androidx.core.content.ContextCompat
import androidx.lifecycle.ViewModelProvider
import com.artisha.glow.ui.ControlScreen
import com.artisha.glow.ui.EffectsScreen
import com.artisha.glow.ui.GlowBackdrop
import com.artisha.glow.ui.GlowColors
import com.artisha.glow.ui.GlowTheme
import com.artisha.glow.ui.MoreScreen
import com.artisha.glow.ui.SensorsScreen
import com.artisha.glow.ui.TimerScreen

private enum class AppTab(val key: String, val label: String, val icon: ImageVector) {
    CONTROL("control", "Пульт", Icons.Filled.Tune),
    EFFECTS("effects", "Эффекты", Icons.Filled.AutoAwesome),
    TIMER("timer", "Таймер", Icons.Filled.Timer),
    SENSORS("sensors", "Датчики", Icons.Filled.Sensors),
    MORE("more", "Ещё", Icons.Filled.Settings),
}

class MainActivity : ComponentActivity() {
    private lateinit var glowVm: GlowViewModel

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        glowVm = ViewModelProvider(this)[GlowViewModel::class.java]
        setContent {
            GlowTheme { GlowApp(glowVm) }
        }
    }

    override fun onStop() {
        super.onStop()
        if (!isChangingConfigurations) glowVm.stopMic()
    }
}

private fun requiredBluetoothPermissions(): Array<String> =
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
        arrayOf(Manifest.permission.BLUETOOTH_SCAN, Manifest.permission.BLUETOOTH_CONNECT)
    } else {
        arrayOf(Manifest.permission.ACCESS_FINE_LOCATION)
    }

@Composable
private fun GlowApp(vm: GlowViewModel) {
    val state by vm.state.collectAsState()
    val snackbarHostState = remember { SnackbarHostState() }
    var tabKey by rememberSaveable { mutableStateOf(AppTab.CONTROL.key) }
    val tab = AppTab.entries.firstOrNull { it.key == tabKey } ?: AppTab.CONTROL
    var requestedEffectTab by remember { mutableStateOf<String?>(null) }

    val context = LocalContext.current
    val btAdapter = remember(context) {
        try { (context.applicationContext.getSystemService(Context.BLUETOOTH_SERVICE) as? BluetoothManager)?.adapter } catch (_: Exception) { null }
    }
    val isBtOn: () -> Boolean = {
        try { btAdapter?.isEnabled == true } catch (_: Exception) { false }
    }

    val enableBtLauncher = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) {
        if (isBtOn()) vm.scanNow() else vm.notify("Bluetooth не включён. Без него не получится найти свет.")
    }
    val btPermissionLauncher = rememberLauncherForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) { result ->
        if (result.isNotEmpty() && result.values.all { it }) {
            if (btAdapter == null) vm.notify("Bluetooth LE не поддерживается на этом смартфоне.")
            else if (isBtOn()) vm.scanNow()
            else enableBtLauncher.launch(Intent(BluetoothAdapter.ACTION_REQUEST_ENABLE))
        } else {
            vm.notify("Нужно разрешение Bluetooth. Нажмите «Найти устройства» ещё раз и разрешите доступ.")
        }
    }
    val onScan: () -> Unit = {
        val missing = requiredBluetoothPermissions().filter {
            ContextCompat.checkSelfPermission(context, it) != PackageManager.PERMISSION_GRANTED
        }
        if (missing.isNotEmpty()) {
            btPermissionLauncher.launch(missing.toTypedArray())
        } else if (btAdapter == null) {
            vm.notify("Bluetooth LE не поддерживается на этом смартфоне.")
        } else if (!isBtOn()) {
            enableBtLauncher.launch(Intent(BluetoothAdapter.ACTION_REQUEST_ENABLE))
        } else {
            vm.scanNow()
        }
    }

    LaunchedEffect(state.toast) {
        val message = state.toast ?: return@LaunchedEffect
        snackbarHostState.showSnackbar(message)
        vm.clearToast()
    }
    LaunchedEffect(tab) {
        if (tab != AppTab.SENSORS) vm.stopMic()
    }

    GlowBackdrop {
        Scaffold(
            containerColor = Color.Transparent,
            contentColor = GlowColors.Text,
            snackbarHost = { SnackbarHost(snackbarHostState) },
            bottomBar = {
                NavigationBar(containerColor = GlowColors.Sidebar, tonalElevation = 0.dp) {
                    AppTab.entries.forEach { item ->
                        NavigationBarItem(
                            selected = tab == item,
                            onClick = { tabKey = item.key },
                            icon = { Icon(item.icon, contentDescription = item.label) },
                            label = { Text(item.label, fontSize = 10.5.sp) },
                            colors = NavigationBarItemDefaults.colors(
                                selectedIconColor = GlowColors.Accent,
                                selectedTextColor = GlowColors.AccentHi,
                                indicatorColor = GlowColors.Accent.copy(alpha = 0.14f),
                                unselectedIconColor = GlowColors.Muted,
                                unselectedTextColor = GlowColors.Muted,
                            ),
                        )
                    }
                }
            },
        ) { innerPadding ->
            Box(Modifier.fillMaxSize().padding(innerPadding)) {
                when (tab) {
                    AppTab.CONTROL -> ControlScreen(vm, state, onScan)
                    AppTab.EFFECTS -> EffectsScreen(
                        vm, state,
                        requestedTab = requestedEffectTab,
                        onRequestedTabHandled = { requestedEffectTab = null },
                    )
                    AppTab.TIMER -> TimerScreen(vm, state)
                    AppTab.SENSORS -> SensorsScreen(vm, state) {
                        vm.setEffectRole(GlowRole.GARLAND)
                        requestedEffectTab = "mic"
                        tabKey = AppTab.EFFECTS.key
                    }
                    AppTab.MORE -> MoreScreen(vm, state)
                }
            }
        }
    }
}
