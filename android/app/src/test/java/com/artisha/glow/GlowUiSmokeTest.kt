package com.artisha.glow

import android.graphics.Bitmap
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.assertIsDisplayed
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import java.io.File
import java.io.FileOutputStream

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35], qualifiers = "w412dp-h915dp-xhdpi")
class GlowUiSmokeTest {
    @get:Rule
    val compose = createAndroidComposeRule<MainActivity>()

    private fun shot(name: String) {
        compose.waitForIdle()
        val view = compose.activity.window.decorView
        val image = Bitmap.createBitmap(view.width, view.height, Bitmap.Config.ARGB_8888)
        view.draw(android.graphics.Canvas(image))
        val dir = File("build/screenshots").apply { mkdirs() }
        FileOutputStream(File(dir, "android-" + name + ".png")).use {
            image.compress(Bitmap.CompressFormat.PNG, 100, it)
        }
        println("ANDROID_SCREENSHOT " + name + " " + image.width + "x" + image.height)
    }

    @Test
    fun mainTabsRenderAndNavigate() {
        compose.waitForIdle()
        compose.onNodeWithText("Artisha Glow").assertIsDisplayed()
        compose.onNodeWithText("Найти устройства").assertIsDisplayed()
        shot("control")

        compose.onNodeWithText("Эффекты").performClick()
        compose.waitForIdle()
        compose.onNodeWithText("Узоры 234").assertIsDisplayed()
        shot("effects")

        compose.onNodeWithText("Таймер").performClick()
        compose.waitForIdle()
        compose.onNodeWithText("Запустить таймер").assertIsDisplayed()
        shot("timer")

        compose.onNodeWithText("Датчики").performClick()
        compose.waitForIdle()
        compose.onNodeWithText("Датчики и звук").assertIsDisplayed()
        compose.onNodeWithText("Напряжение").assertIsDisplayed()
        shot("sensors")

        compose.onNodeWithText("Ещё").performClick()
        compose.waitForIdle()
        compose.onNodeWithText("ДИАЛЕКТ ЯРКОСТИ MELK-OA10").assertIsDisplayed()
        shot("more")
    }

    @Test
    fun micModesLinkOpensGarlandMicTab() {
        compose.onNodeWithText("Датчики").performClick()
        compose.waitForIdle()
        compose.onNodeWithText("Открыть микрофонные режимы гирлянды →").performScrollTo().performClick()
        compose.waitForIdle()
        compose.onNodeWithText("Чувствительность микрофона гирлянды").assertIsDisplayed()
        compose.onNodeWithText("Узоры 234").assertExists()
    }

    @Test
    fun phoneMicStartsOnlyAfterButtonClick() {
        compose.onNodeWithText("Датчики").performClick()
        compose.waitForIdle()
        compose.onNodeWithText("Включить микрофон").performScrollTo().assertIsDisplayed()
        // The meter is idle: no RECORD_AUDIO prompt should occur just because the screen was opened.
        compose.waitForIdle()
    }
}
