package com.bundestip.app

import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

/** Reads predictions from the BundesTip local backend over HTTP (JSON). No personal data is sent. */
class PredictionRepository(private val baseUrl: String) {

    private fun get(path: String): String {
        val conn = URL(baseUrl.trimEnd('/') + path).openConnection() as HttpURLConnection
        conn.connectTimeout = 8000
        conn.readTimeout = 8000
        try {
            val code = conn.responseCode
            val text = (if (code in 200..299) conn.inputStream else conn.errorStream).bufferedReader().use { it.readText() }
            check(code in 200..299) { "Server answered $code" }
            return text
        } finally {
            conn.disconnect()
        }
    }

    fun predictions(): List<Prediction> {
        val arr = JSONObject(get("/api/predictions")).getJSONArray("predictions")
        return parseList(arr)
    }

    fun models(): List<ModelInfo> {
        val arr = JSONArray(get("/api/models"))
        return (0 until arr.length()).map { parseModel(arr.getJSONObject(it)) }
    }

    fun detail(id: Int): FixtureDetail {
        val o = JSONObject(get("/api/predictions/$id"))
        val models = o.getJSONArray("models")
        return FixtureDetail(
            prediction = parsePrediction(o.getJSONObject("prediction")),
            allModels = parseList(o.getJSONArray("all_models")),
            models = (0 until models.length()).map { parseModel(models.getJSONObject(it)) },
        )
    }

    companion object {
        fun parseList(arr: JSONArray) = (0 until arr.length()).map { parsePrediction(arr.getJSONObject(it)) }

        fun parsePrediction(o: JSONObject) = Prediction(
            id = o.getInt("id"),
            fixtureDate = o.getString("fixture_date"),
            kickoff = o.optString("kickoff", ""),
            home = o.getString("home"),
            away = o.getString("away"),
            pHome = o.getDouble("p_home"),
            pDraw = o.getDouble("p_draw"),
            pAway = o.getDouble("p_away"),
            model = o.getString("model"),
            updated = o.getString("updated"),
        )

        fun parseModel(o: JSONObject) = ModelInfo(
            model = o.getString("model"),
            testMatches = o.getInt("test_matches"),
            testAccuracy = o.getDouble("test_accuracy"),
            testF1Macro = o.getDouble("test_f1_macro"),
            trainedOnMatches = o.getInt("trained_on_matches"),
            trainedUpTo = o.getString("trained_up_to"),
            isDefault = o.getInt("is_default") == 1,
        )
    }
}
