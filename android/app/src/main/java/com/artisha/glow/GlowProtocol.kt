package com.artisha.glow

import java.util.UUID

/** Роли устройств. Имена и ключи совпадают с Windows-версией и JSON-каталогом. */
enum class GlowRole(val key: String, val labelRu: String, val defaultColor: String) {
    STRIP("strip", "Лента", "#63D7FF"),
    GARLAND("garland", "Гирлянда", "#8FA8FF");

    companion object {
        fun fromKey(key: String): GlowRole? = entries.firstOrNull { it.key == key }
    }
}

/** Выбранная цель для команд пульта: одно устройство или оба. */
enum class GlowTarget(val key: String, val labelRu: String, val roles: List<GlowRole>) {
    STRIP("strip", "Лента", listOf(GlowRole.STRIP)),
    GARLAND("garland", "Гирлянда", listOf(GlowRole.GARLAND)),
    BOTH("both", "Обе", listOf(GlowRole.STRIP, GlowRole.GARLAND));

    val primaryRole: GlowRole
        get() = if (this == STRIP) GlowRole.STRIP else GlowRole.GARLAND

    companion object {
        fun fromKey(key: String): GlowTarget = entries.firstOrNull { it.key == key } ?: BOTH
    }
}

/** Диалекты яркости MELK-OA10, собранные из открытых исследований протокола. */
enum class BrightnessDialect(val key: String, val labelRu: String) {
    AUTO("auto", "Авто · все известные варианты"),
    OFFICIAL("official", "Lotus Lamp X · 7E 04 01 … 01 FF 02 01"),
    V04("v04", "MELK v04 · 7E 04 01 … FF 00 FF"),
    LEGACY("legacy", "Классический · 7E 00 01"),
    V07("v07", "MELK v07 · 7E 07 01");

    companion object {
        fun fromKey(key: String): BrightnessDialect = entries.firstOrNull { it.key == key } ?: AUTO
    }
}

const val BRIGHTNESS_MAX = 100
const val BOOST_MAX = 255
const val DEFAULT_BOOST_LEVEL = 130
const val DEFAULT_MIC_SENSITIVITY = 50

val SERVICE_UUID: UUID = UUID.fromString("0000fff0-0000-1000-8000-00805f9b34fb")
val WRITE_UUID: UUID = UUID.fromString("0000fff3-0000-1000-8000-00805f9b34fb")
val NOTIFY_UUID: UUID = UUID.fromString("0000fff4-0000-1000-8000-00805f9b34fb")

fun clamp(value: Int, lo: Int, hi: Int): Int = if (value < lo) lo else if (value > hi) hi else value

/** Вернуть роль устройства по рекламному имени или null. */
fun classifyBleName(name: String?): GlowRole? {
    val norm = (name ?: "").trim().uppercase()
    return when {
        norm.startsWith("MELK-OA10") -> GlowRole.GARLAND
        norm.startsWith("ELK-BLEDOM") -> GlowRole.STRIP
        else -> null
    }
}

private fun frame(vararg values: Int): ByteArray = ByteArray(values.size) { values[it].toByte() }

fun powerFrame(on: Boolean): ByteArray =
    if (on) frame(0x7E, 0x00, 0x04, 0xF0, 0x00, 0x01, 0xFF, 0x00, 0xEF)
    else frame(0x7E, 0x00, 0x04, 0x00, 0x00, 0x00, 0xFF, 0x00, 0xEF)

fun colorFrame(r: Int, g: Int, b: Int): ByteArray =
    frame(0x7E, 0x00, 0x05, 0x03, clamp(r, 0, 255), clamp(g, 0, 255), clamp(b, 0, 255), 0x00, 0xEF)

fun speedFrame(level: Int): ByteArray =
    frame(0x7E, 0x00, 0x02, clamp(level, 0, 100), 0x00, 0x00, 0x00, 0x00, 0xEF)

fun stripBrightnessFrame(level: Int): ByteArray =
    frame(0x7E, 0x00, 0x01, clamp(level, 0, 100), 0x00, 0x00, 0x00, 0x00, 0xEF)

private fun melkBrightnessFrame(dialect: BrightnessDialect, level: Int): ByteArray {
    val lv = clamp(level, 0, 255)
    return when (dialect) {
        BrightnessDialect.LEGACY -> frame(0x7E, 0x00, 0x01, lv, 0x00, 0x00, 0x00, 0x00, 0xEF)
        BrightnessDialect.V04 -> frame(0x7E, 0x04, 0x01, lv, 0xFF, 0x00, 0xFF, 0x00, 0xEF)
        BrightnessDialect.OFFICIAL -> frame(0x7E, 0x04, 0x01, lv, 0x01, 0xFF, 0x02, 0x01, 0xEF)
        BrightnessDialect.V07 -> frame(0x7E, 0x07, 0x01, lv, 0xFF, 0xFF, 0xFF, 0x00, 0xEF)
        BrightnessDialect.AUTO -> error("AUTO не имеет одного кадра")
    }
}

/**
 * Кадры яркости для роли. Для ленты — строго 0..100. Для гирлянды авто-режим
 * отправляет все известные диалекты, выбранный — ровно один.
 */
fun brightnessFrames(role: GlowRole, level: Int, dialect: BrightnessDialect = BrightnessDialect.AUTO): List<ByteArray> {
    if (role == GlowRole.STRIP) return listOf(stripBrightnessFrame(level))
    if (dialect != BrightnessDialect.AUTO) return listOf(melkBrightnessFrame(dialect, level))
    return listOf(
        melkBrightnessFrame(BrightnessDialect.OFFICIAL, level),
        melkBrightnessFrame(BrightnessDialect.V04, level),
        melkBrightnessFrame(BrightnessDialect.LEGACY, level),
        melkBrightnessFrame(BrightnessDialect.V07, level),
    )
}

fun classicEffectFrame(effectId: Int): ByteArray =
    frame(0x7E, 0x00, 0x03, clamp(effectId, 0, 255), 0x03, 0x00, 0x00, 0x00, 0xEF)

/** Symphony / RGBIC-узоры MELK: подтип 0x06. Только гирлянда. */
fun patternFrame(patternId: Int): ByteArray =
    frame(0x7E, 0x07, 0x03, clamp(patternId, 0, 255), 0x06, 0xFF, 0xFF, 0x00, 0xEF)

fun micEffectFrame(effectId: Int): ByteArray =
    frame(0x7E, 0x07, 0x03, clamp(effectId, 0, 255), 0x04, 0xFF, 0xFF, 0x00, 0xEF)

fun micSensitivityFrame(level: Int): ByteArray =
    frame(0x7E, 0x07, 0x06, clamp(level, 0, 100), 0xFF, 0xFF, 0xFF, 0x00, 0xEF)

fun effectFrames(role: GlowRole, kind: String, effectId: Int, speed: Int): List<ByteArray> {
    return when (kind) {
        "classic" -> listOf(classicEffectFrame(effectId), speedFrame(speed))
        "pattern" -> listOf(patternFrame(effectId), speedFrame(speed))
        "mic" -> listOf(micEffectFrame(effectId))
        else -> throw IllegalArgumentException("Неизвестный тип эффекта: $kind")
    }
}

fun takeCompatibleBrightness(role: GlowRole, value: Int): Int =
    if (role == GlowRole.STRIP) clamp(value, 0, BRIGHTNESS_MAX) else clamp(value, 0, BOOST_MAX)

fun dedupeFrames(frames: Iterable<ByteArray>): List<ByteArray> {
    val seen = mutableSetOf<String>()
    val out = ArrayList<ByteArray>()
    for (frame in frames) {
        val key = frame.joinToString("") { "%02X".format(it) }
        if (seen.add(key)) out.add(frame)
    }
    return out
}

fun ByteArray.hexString(upper: Boolean = true): String {
    val fmt = if (upper) "%02X" else "%02x"
    return joinToString(" ") { fmt.format(it) }
}
