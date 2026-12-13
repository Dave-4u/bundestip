package com.bundestip.app

/** One stored prediction from the local backend. Probabilities are between 0 and 1. */
data class Prediction(
    val id: Int,
    val fixtureDate: String,
    val kickoff: String,
    val home: String,
    val away: String,
    val pHome: Double,
    val pDraw: Double,
    val pAway: Double,
    val model: String,
    val updated: String,
)

/** Test results of one model, as stored in the backend. */
data class ModelInfo(
    val model: String,
    val testMatches: Int,
    val testAccuracy: Double,
    val testF1Macro: Double,
    val trainedOnMatches: Int,
    val trainedUpTo: String,
    val isDefault: Boolean,
)

data class FixtureDetail(val prediction: Prediction, val allModels: List<Prediction>, val models: List<ModelInfo>)

fun pct(p: Double): String = "${Math.round(p * 100)}%"
