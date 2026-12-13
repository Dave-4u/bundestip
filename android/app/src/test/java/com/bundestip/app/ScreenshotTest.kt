package com.bundestip.app

import android.graphics.Bitmap
import android.graphics.Canvas
import androidx.activity.ComponentActivity
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.assertIsDisplayed
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import java.io.File

/**
 * Renders the real BundesTip screens with live data read from the running local backend
 * (system property backendUrl) and saves PNG screenshots. Nothing here is mocked.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [34], qualifiers = "w411dp-h891dp-xxhdpi")
class ScreenshotTest {
    @get:Rule val rule = createAndroidComposeRule<ComponentActivity>()
    private val url = System.getProperty("backendUrl") ?: "http://127.0.0.1:8000"
    private val shots = File(System.getProperty("shotsDir") ?: "build/screens")
    private val repo = PredictionRepository(url)

    private fun shot(name: String) {
        rule.waitForIdle()
        rule.mainClock.advanceTimeBy(1000)
        shots.mkdirs()
        val view = rule.activity.window.decorView
        val bmp = Bitmap.createBitmap(view.width, view.height, Bitmap.Config.ARGB_8888)
        rule.runOnUiThread { view.draw(Canvas(bmp)) }
        File(shots, "$name.png").outputStream().use { bmp.compress(Bitmap.CompressFormat.PNG, 100, it) }
    }

    @Test fun fixtureListWithRealPredictions() {
        val preds = repo.predictions()
        val models = repo.models()
        assertTrue("backend returned no predictions", preds.isNotEmpty())
        rule.setContent { BundesTipTheme { FixtureListScreen(ListState.Loaded(preds, models), onOpen = {}, onRetry = {}) } }
        rule.onNodeWithText("BundesTip").assertIsDisplayed()
        shot("01_fixture_list")
    }

    @Test fun fixtureDetailWithRealPredictions() {
        val first = repo.predictions().first()
        val detail = repo.detail(first.id)
        rule.setContent { BundesTipTheme { FixtureDetailScreen(DetailState.Loaded(detail), onBack = {}) } }
        rule.onNodeWithText("Match details").assertIsDisplayed()
        shot("02_fixture_detail")
    }

    @Test fun fixtureDetailSecondMatch() {
        val p = repo.predictions()[5]
        rule.setContent { BundesTipTheme { FixtureDetailScreen(DetailState.Loaded(repo.detail(p.id)), onBack = {}) } }
        shot("03_fixture_detail_other_match")
    }

    @Test fun serverOfflineMessage() {
        rule.setContent { BundesTipTheme { FixtureListScreen(ListState.Error("Could not reach the BundesTip server. Check that it is running and try again."), onOpen = {}, onRetry = {}) } }
        shot("04_server_offline")
    }
}
