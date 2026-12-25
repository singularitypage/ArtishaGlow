package com.artisha.glow

import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class GlowProtocolTest {
    private fun bytes(vararg v: Int) = ByteArray(v.size) { v[it].toByte() }

    @Test fun powerFramesMatchWindows() {
        assertArrayEquals(bytes(0x7E, 0x00, 0x04, 0xF0, 0x00, 0x01, 0xFF, 0x00, 0xEF), powerFrame(true))
        assertArrayEquals(bytes(0x7E, 0x00, 0x04, 0x00, 0x00, 0x00, 0xFF, 0x00, 0xEF), powerFrame(false))
    }

    @Test fun colorFrameAndClamp() {
        assertArrayEquals(bytes(0x7E, 0x00, 0x05, 0x03, 0xFF, 0x00, 0x80, 0x00, 0xEF), colorFrame(300, -3, 128))
        assertEquals("7E 00 05 03 00 00 00 00 EF", colorFrame(0, 0, 0).hexString())
    }

    @Test fun stripAndGarlandBrightnessDiffer() {
        assertArrayEquals(bytes(0x7E, 0x00, 0x01, 0x64, 0x00, 0x00, 0x00, 0x00, 0xEF), stripBrightnessFrame(200))
        val auto = brightnessFrames(GlowRole.GARLAND, 130)
        assertEquals(4, auto.size)
        assertEquals(4, auto.map { it.hexString() }.distinct().size)
        assertEquals(listOf("7E 04 01 82 01 FF 02 01 EF"), brightnessFrames(GlowRole.GARLAND, 130, BrightnessDialect.OFFICIAL).map { it.hexString() })
        assertEquals(1, brightnessFrames(GlowRole.STRIP, 130).size)
    }

    @Test fun effectsBuildExpectedFrames() {
        assertEquals("7E 00 03 87 03 00 00 00 EF", classicEffectFrame(0x87).hexString())
        assertEquals("7E 07 03 D4 06 FF FF 00 EF", patternFrame(212).hexString())
        assertEquals("7E 07 03 86 04 FF FF 00 EF", micEffectFrame(0x86).hexString())
        assertEquals("7E 07 06 32 FF FF FF 00 EF", micSensitivityFrame(50).hexString())
        assertEquals(listOf("7E 00 03 87 03 00 00 00 EF", "7E 00 02 2D 00 00 00 00 EF"), effectFrames(GlowRole.STRIP, "classic", 0x87, 45).map { it.hexString() })
    }

    @Test fun classifiesBleNames() {
        assertEquals(GlowRole.GARLAND, classifyBleName("MELK-OA10   03"))
        assertEquals(GlowRole.STRIP, classifyBleName("ELK-BLEDOM"))
        assertNull(classifyBleName("Mi Band 9"))
        assertNull(classifyBleName(null))
    }

    @Test fun brightnessRespectsBoostSemantics() {
        assertEquals(100, takeCompatibleBrightness(GlowRole.STRIP, 220))
        assertEquals(220, takeCompatibleBrightness(GlowRole.GARLAND, 220))
        assertEquals(4, brightnessFrames(GlowRole.GARLAND, 255).size)
        assertNotEquals(brightnessFrames(GlowRole.GARLAND, 99).map { it.hexString() }, brightnessFrames(GlowRole.GARLAND, 100).map { it.hexString() })
        assertTrue(brightnessFrames(GlowRole.GARLAND, 0).map { it.hexString() }.all { it.length == 26 })
    }
}
