package com.bundestip.app

import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import kotlin.math.abs

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class RepositoryTest {
    @Test fun parsesBackendRecord() {
        val o = JSONObject("""{"id":3,"fixture_date":"2026-12-13","kickoff":"14:30","home":"A","away":"B","p_home":0.5,"p_draw":0.3,"p_away":0.2,"model":"XGBoost","updated":"2026-12-12T21:00:00"}""")
        val p = PredictionRepository.parsePrediction(o)
        assertEquals("A", p.home); assertEquals(0.3, p.pDraw, 1e-9); assertEquals("50%", pct(p.pHome))
    }

    @Test fun liveBackendProbabilitiesSumToOne() {
        val repo = PredictionRepository(System.getProperty("backendUrl") ?: "http://127.0.0.1:8000")
        val list = repo.predictions()
        assertTrue(list.isNotEmpty())
        list.forEach { assertTrue(abs(it.pHome + it.pDraw + it.pAway - 1.0) < 0.002) }
    }
}
