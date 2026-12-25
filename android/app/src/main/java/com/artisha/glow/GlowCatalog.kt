package com.artisha.glow

import org.json.JSONArray

data class GlowEffect(
    val key: String,
    val kind: String,
    val id: Int,
    val nameRu: String,
    val nameEn: String,
    val category: String,
    val categoryRu: String,
) {
    val displayName: String get() = nameRu.ifBlank { nameEn }
}

data class GlowScene(val id: String, val name: String, val color: String, val brightness: Int)

data class EffectTab(val kind: String, val label: String, val count: Int)

val QUICK_SCENES: List<GlowScene> = listOf(
    GlowScene("sunset", "Закат", "#FF833D", 70),
    GlowScene("cinema", "Кино", "#FFB36B", 22),
    GlowScene("lavender", "Лаванда", "#A78BFA", 55),
    GlowScene("mint", "Мята", "#4DE3B0", 50),
    GlowScene("party", "Пати", "#FF4F8B", 88),
    GlowScene("night", "Ночь", "#FF5C6C", 12),
)

/**
 * Каталог эффектов, перенесённый из Windows-версии. 234 узора MELK читаются
 * из того же самого garland_patterns.json, что и на десктопе.
 */
class GlowCatalog(patternList: List<GlowEffect>) {
    val patterns: List<GlowEffect> = patternList
    val classic: List<GlowEffect> = classicEffects()
    val mic: List<GlowEffect> = micEffects()

    val patternCategories: List<Pair<String, String>> = run {
        val all = linkedMapOf<String, String>()
        for (effect in patterns) all.putIfAbsent(effect.category, effect.categoryRu)
        val ordered = PATTERN_CATEGORY_ORDER.filter { it in all } + all.keys.filter { it !in PATTERN_CATEGORY_ORDER }
        ordered.map { it to (all[it] ?: it) }
    }

    val patternsByCategory: Map<String, List<GlowEffect>> = patterns.groupBy { it.category }

    fun tabsFor(role: GlowRole): List<EffectTab> =
        if (role == GlowRole.STRIP) listOf(EffectTab("classic", "Классика", classic.size))
        else listOf(
            EffectTab("pattern", "Узоры", patterns.size),
            EffectTab("classic", "Классика", classic.size),
            EffectTab("mic", "Микрофон", mic.size),
        )

    fun effectsFor(kind: String): List<GlowEffect> = when (kind) {
        "pattern" -> patterns
        "classic" -> classic
        "mic" -> mic
        else -> emptyList()
    }

    fun effectByKey(key: String?): GlowEffect? =
        (classic + mic + patterns).firstOrNull { it.key == key }

    companion object {
        val PATTERN_CATEGORY_ORDER = listOf("Basic", "Trans", "Curtain", "Water", "Flow", "Tail", "Run", "RunBack", "Other")

        private val CLASSIC_RAW = listOf(
            Triple(0x87, "Прыжки RGB", "Jump RGB"),
            Triple(0x88, "Прыжки 7 цветов", "Jump 7 colors"),
            Triple(0x89, "Переливы RGB", "Crossfade RGB"),
            Triple(0x8A, "Переливы 7 цветов", "Crossfade 7 colors"),
            Triple(0x8B, "Красный перелив", "Crossfade red"),
            Triple(0x8C, "Зелёный перелив", "Crossfade green"),
            Triple(0x8D, "Синий перелив", "Crossfade blue"),
            Triple(0x8E, "Жёлтый перелив", "Crossfade yellow"),
            Triple(0x8F, "Бирюзовый перелив", "Crossfade cyan"),
            Triple(0x90, "Пурпурный перелив", "Crossfade magenta"),
            Triple(0x91, "Белый перелив", "Crossfade white"),
            Triple(0x92, "Красно-зелёный перелив", "Crossfade red-green"),
            Triple(0x93, "Красно-синий перелив", "Crossfade red-blue"),
            Triple(0x94, "Зелёно-синий перелив", "Crossfade green-blue"),
            Triple(0x95, "Мигание 7 цветов", "Blink 7 colors"),
            Triple(0x96, "Красное мигание", "Blink red"),
            Triple(0x97, "Зелёное мигание", "Blink green"),
            Triple(0x98, "Синее мигание", "Blink blue"),
            Triple(0x99, "Жёлтое мигание", "Blink yellow"),
            Triple(0x9A, "Бирюзовое мигание", "Blink cyan"),
            Triple(0x9B, "Пурпурное мигание", "Blink magenta"),
            Triple(0x9C, "Белое мигание", "Blink white"),
        )

        private val MIC_RAW = listOf(
            Triple(0x80, "Энергия 1", "Energy 1"),
            Triple(0x81, "Ритм 1", "Rhythm 1"),
            Triple(0x82, "Спектр 1", "Spectrum 1"),
            Triple(0x83, "Прокрутка 1", "Scroll 1"),
            Triple(0x84, "Энергия 2", "Energy 2"),
            Triple(0x85, "Ритм 2", "Rhythm 2"),
            Triple(0x86, "Спектр 2", "Spectrum 2"),
            Triple(0x87, "Прокрутка 2", "Scroll 2"),
        )

        private fun classicEffects(): List<GlowEffect> = CLASSIC_RAW.map { (id, ru, en) ->
            GlowEffect("classic:$id", "classic", id, ru, en, "classic", "Классика")
        }

        private fun micEffects(): List<GlowEffect> = MIC_RAW.map { (id, ru, en) ->
            GlowEffect("mic:$id", "mic", id, ru, en, "mic", "Микрофон")
        }

        fun parsePatterns(json: String): List<GlowEffect> {
            val arr = JSONArray(json)
            val out = ArrayList<GlowEffect>(arr.length())
            for (i in 0 until arr.length()) {
                val o = arr.getJSONObject(i)
                val id = o.getInt("id")
                out.add(
                    GlowEffect(
                        key = "pattern:$id",
                        kind = "pattern",
                        id = id,
                        nameRu = o.optString("name_ru", ""),
                        nameEn = o.optString("name_en", ""),
                        category = o.optString("tab", "Other"),
                        categoryRu = o.optString("tab_ru", "Другое"),
                    )
                )
            }
            return out
        }

        fun fromJson(json: String): GlowCatalog = GlowCatalog(parsePatterns(json))
    }
}
