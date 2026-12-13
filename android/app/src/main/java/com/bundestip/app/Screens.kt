package com.bundestip.app

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import java.time.LocalDate
import java.time.format.DateTimeFormatter
import java.util.Locale

private val dayFmt = DateTimeFormatter.ofPattern("EEEE d MMMM yyyy", Locale.UK)
fun niceDate(iso: String): String = runCatching { LocalDate.parse(iso).format(dayFmt) }.getOrDefault(iso)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun TopBar(title: String, subtitle: String?, onBack: (() -> Unit)? = null) {
    Column(Modifier.fillMaxWidth().background(Color(0xFF212121)).padding(horizontal = 16.dp, vertical = 14.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            if (onBack != null) {
                Text("<  Back", color = Color.White, fontSize = 15.sp, modifier = Modifier.clickable { onBack() }.padding(end = 16.dp))
            }
            Text(title, color = Color.White, fontSize = 22.sp, fontWeight = FontWeight.Bold)
        }
        if (subtitle != null) Text(subtitle, color = Color(0xFFBDBDBD), fontSize = 13.sp)
    }
}

@Composable
fun ProbabilityBar(p: Prediction, height: Int = 10) {
    Row(Modifier.fillMaxWidth().height(height.dp).clip(RoundedCornerShape(5.dp))) {
        if (p.pHome > 0) Box(Modifier.weight(p.pHome.toFloat()).fillMaxHeight().background(HomeColor))
        if (p.pDraw > 0) Box(Modifier.weight(p.pDraw.toFloat()).fillMaxHeight().background(DrawColor))
        if (p.pAway > 0) Box(Modifier.weight(p.pAway.toFloat()).fillMaxHeight().background(AwayColor))
    }
}

@Composable
fun FixtureListScreen(state: ListState, onOpen: (Int) -> Unit, onRetry: () -> Unit) {
    val model = (state as? ListState.Loaded)?.models?.firstOrNull { it.isDefault }?.model
    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        TopBar("BundesTip", "Bundesliga match predictions" + (model?.let { " · $it model" } ?: ""))
        when (state) {
            is ListState.Loading -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
            is ListState.Error -> Column(Modifier.fillMaxSize().padding(24.dp), verticalArrangement = Arrangement.Center, horizontalAlignment = Alignment.CenterHorizontally) {
                Text(state.message, textAlign = TextAlign.Center)
                Spacer(Modifier.height(12.dp))
                Button(onClick = onRetry) { Text("Try again") }
            }
            is ListState.Loaded -> {
                val byDate = state.predictions.groupBy { it.fixtureDate }
                LazyColumn(contentPadding = PaddingValues(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    byDate.forEach { (date, games) ->
                        item(key = "h$date") {
                            Text(niceDate(date), fontWeight = FontWeight.SemiBold, fontSize = 14.sp, color = Color(0xFF424242), modifier = Modifier.padding(top = 6.dp, bottom = 2.dp))
                        }
                        items(games, key = { it.id }) { p -> FixtureCard(p) { onOpen(p.id) } }
                    }
                    item { Legend() }
                }
            }
        }
    }
}

@Composable
fun FixtureCard(p: Prediction, onClick: () -> Unit) {
    Card(Modifier.fillMaxWidth().clickable { onClick() }, colors = CardDefaults.cardColors(containerColor = Color.White), elevation = CardDefaults.cardElevation(1.dp)) {
        Column(Modifier.padding(12.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("${p.home}  v  ${p.away}", fontWeight = FontWeight.Bold, fontSize = 16.sp, modifier = Modifier.weight(1f))
                Text(p.kickoff, fontSize = 13.sp, color = Color(0xFF757575))
            }
            Spacer(Modifier.height(8.dp))
            ProbabilityBar(p)
            Spacer(Modifier.height(6.dp))
            Row {
                Text("Home ${pct(p.pHome)}", color = HomeColor, fontSize = 13.sp, fontWeight = FontWeight.SemiBold, modifier = Modifier.weight(1f))
                Text("Draw ${pct(p.pDraw)}", color = Color(0xFF616161), fontSize = 13.sp, fontWeight = FontWeight.SemiBold, modifier = Modifier.weight(1f), textAlign = TextAlign.Center)
                Text("Away ${pct(p.pAway)}", color = AwayColor, fontSize = 13.sp, fontWeight = FontWeight.SemiBold, modifier = Modifier.weight(1f), textAlign = TextAlign.End)
            }
        }
    }
}

@Composable
fun Legend() {
    Text("Kick-off times are as listed in the Football-Data.co.uk fixtures file. Percentages are model estimates, not guaranteed results.",
        fontSize = 11.sp, color = Color(0xFF757575), modifier = Modifier.padding(top = 8.dp))
}

@Composable
fun FixtureDetailScreen(state: DetailState, onBack: () -> Unit) {
    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        TopBar("Match details", null, onBack)
        when (state) {
            is DetailState.Loading -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
            is DetailState.Error -> Text(state.message, Modifier.padding(24.dp))
            is DetailState.Loaded -> DetailBody(state.detail)
        }
    }
}

@Composable
private fun BigNumber(label: String, value: Double, color: Color, modifier: Modifier) {
    Column(modifier, horizontalAlignment = Alignment.CenterHorizontally) {
        Text(pct(value), fontSize = 30.sp, fontWeight = FontWeight.Bold, color = color)
        Text(label, fontSize = 13.sp, color = Color(0xFF616161))
    }
}

@Composable
fun DetailBody(d: FixtureDetail) {
    val p = d.prediction
    val info = d.models.firstOrNull { it.model == p.model }
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(16.dp)) {
        Text(p.home, fontSize = 24.sp, fontWeight = FontWeight.Bold)
        Text("v", fontSize = 14.sp, color = Color(0xFF757575))
        Text(p.away, fontSize = 24.sp, fontWeight = FontWeight.Bold)
        Text("${niceDate(p.fixtureDate)}, ${p.kickoff}", fontSize = 14.sp, color = Color(0xFF616161), modifier = Modifier.padding(top = 4.dp))
        Spacer(Modifier.height(16.dp))
        Card(colors = CardDefaults.cardColors(containerColor = Color.White)) {
            Column(Modifier.padding(16.dp)) {
                Text("Chances from the ${p.model} model", fontWeight = FontWeight.SemiBold)
                Spacer(Modifier.height(12.dp))
                Row(Modifier.fillMaxWidth()) {
                    BigNumber("Home win", p.pHome, HomeColor, Modifier.weight(1f))
                    BigNumber("Draw", p.pDraw, Color(0xFF616161), Modifier.weight(1f))
                    BigNumber("Away win", p.pAway, AwayColor, Modifier.weight(1f))
                }
                Spacer(Modifier.height(12.dp))
                ProbabilityBar(p, 14)
            }
        }
        Spacer(Modifier.height(16.dp))
        Text("All three models", fontWeight = FontWeight.SemiBold, modifier = Modifier.padding(bottom = 6.dp))
        Card(colors = CardDefaults.cardColors(containerColor = Color.White)) {
            Column(Modifier.padding(12.dp)) {
                Row { listOf("Model", "Home", "Draw", "Away").forEachIndexed { i, h -> Text(h, fontSize = 13.sp, fontWeight = FontWeight.Bold, modifier = Modifier.weight(if (i == 0) 2f else 1f), textAlign = if (i == 0) TextAlign.Start else TextAlign.End) } }
                HorizontalDivider(Modifier.padding(vertical = 6.dp))
                d.allModels.forEach { m ->
                    Row(Modifier.padding(vertical = 3.dp)) {
                        Text(m.model, fontSize = 13.sp, modifier = Modifier.weight(2f))
                        Text(pct(m.pHome), fontSize = 13.sp, modifier = Modifier.weight(1f), textAlign = TextAlign.End)
                        Text(pct(m.pDraw), fontSize = 13.sp, modifier = Modifier.weight(1f), textAlign = TextAlign.End)
                        Text(pct(m.pAway), fontSize = 13.sp, modifier = Modifier.weight(1f), textAlign = TextAlign.End)
                    }
                }
            }
        }
        Spacer(Modifier.height(16.dp))
        if (info != null) {
            Text("How reliable is this? The ${info.model} model picked the right result in " +
                "${Math.round(info.testAccuracy * info.testMatches)} of ${info.testMatches} completed 2026/27 matches " +
                "(${String.format(Locale.UK, "%.1f", info.testAccuracy * 100)}%) when tested in date order. " +
                "It was trained on ${info.trainedOnMatches} matches up to ${niceDate(info.trainedUpTo)}.",
                fontSize = 13.sp, color = Color(0xFF424242))
            Spacer(Modifier.height(8.dp))
        }
        Text("These numbers are estimates for information only. Football results are uncertain and draws are especially hard to predict.",
            fontSize = 12.sp, color = Color(0xFF757575))
        Text("Last updated: ${p.updated.replace('T', ' ')}", fontSize = 12.sp, color = Color(0xFF757575), modifier = Modifier.padding(top = 6.dp))
    }
}
