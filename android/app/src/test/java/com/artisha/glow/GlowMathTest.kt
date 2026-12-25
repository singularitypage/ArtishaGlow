package com.artisha.glow

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class GlowMathTest {
    @Test fun silenceIsMinus120() {
        assertEquals(-120f, pcm16Db(ShortArray(1024)), 0.01f)
        assertEquals(0f, levelPercent(-120f), 0.01f)
    }

    @Test fun fullScaleSineIsNearZeroDb() {
        val buf = ShortArray(4410) { i -> (Math.sin(2.0 * Math.PI * 440 * i / 44100) * 20000).toInt().toShort() }
        val db = pcm16Db(buf)
        assertTrue("db=$db", db > -8f && db < -7f)
        assertTrue(levelPercent(db) > 85f)
    }

    @Test fun levelScaleClamps() {
        assertEquals(0f, levelPercent(-100f), 0.01f)
        assertEquals(100f, levelPercent(2f), 0.01f)
        assertEquals(50f, levelPercent(-30f), 0.01f)
    }
}
