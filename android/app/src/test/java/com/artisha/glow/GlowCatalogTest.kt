package com.artisha.glow

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class GlowCatalogTest {
    private fun json(): String {
        val f = listOf(File("src/main/assets/garland_patterns.json"), File("app/src/main/assets/garland_patterns.json")).firstOrNull { it.exists() }
        assertNotNull("garland_patterns.json not found from " + File(".").absolutePath, f)
        return f!!.readText(Charsets.UTF_8)
    }

    private fun catalog() = GlowCatalog.fromJson(json())

    @Test fun all234PatternsLoadWithNineCategories() {
        val c = catalog()
        assertEquals(234, c.patterns.size)
        assertEquals(9, c.patternCategories.size)
        assertEquals("Автоперебор", c.patterns.first().displayName)
        assertEquals("Basic", c.patterns.first().category)
        assertEquals(234, c.patterns.map { it.id }.distinct().size)
    }

    @Test fun classicAndMicCountsMatchWindows() {
        val c = catalog()
        assertEquals(22, c.classic.size)
        assertEquals(8, c.mic.size)
        assertEquals(0x87, c.classic.first().id)
        assertEquals(0x9C, c.classic.last().id)
        assertEquals(0x80, c.mic.first().id)
        assertEquals(0x87, c.mic.last().id)
        assertEquals("Энергия 1", c.mic.first().displayName)
        assertEquals("Белое мигание", c.classic.last().displayName)
    }

    @Test fun tabsMatchDeviceSupport() {
        val c = catalog()
        assertEquals(listOf("classic"), c.tabsFor(GlowRole.STRIP).map { it.kind })
        assertEquals(listOf("pattern", "classic", "mic"), c.tabsFor(GlowRole.GARLAND).map { it.kind })
        assertEquals(234, c.tabsFor(GlowRole.GARLAND)[0].count)
    }

    @Test fun scenesMatchWindowsVersion() {
        assertEquals(6, QUICK_SCENES.size)
        assertEquals("#FF833D", QUICK_SCENES.first().color)
        assertEquals(70, QUICK_SCENES.first().brightness)
    }
}
