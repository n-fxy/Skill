package com.simple.irremote

import android.content.Context

/**
 * Loads IR patterns from assets/ircodes.txt (generated from Flipper-IRDB) at
 * runtime. Kept out of code to avoid the JVM 64KB static-initializer limit.
 *
 * Line format (tab-separated):
 *   RECV  <receiverName>
 *   S     <label> <freqHz> <us,us,...>        receiver signal
 *   CS    <brand>                              start a TV codeset
 *   K     <KEY>   <freqHz> <us,us,...>         a key in the current codeset
 *   SCAN  <label> <freqHz> <us,us,...>         a power-scan entry
 */
object IrCodes {

    class Sig(val label: String, val freq: Int, val pattern: IntArray)
    class Codeset(val name: String, val map: Map<String, Sig>)

    var receiverName: String = "Receiver"; private set
    val receiver = ArrayList<Sig>()
    val tvCodesets = ArrayList<Codeset>()
    val tvPowerScan = ArrayList<Sig>()

    @Volatile private var loaded = false

    fun load(ctx: Context) {
        if (loaded) return
        synchronized(this) {
            if (loaded) return
            receiver.clear(); tvCodesets.clear(); tvPowerScan.clear()

            var curName: String? = null
            var curMap: LinkedHashMap<String, Sig>? = null

            fun flush() {
                val n = curName; val m = curMap
                if (n != null && m != null) tvCodesets.add(Codeset(n, m))
                curName = null; curMap = null
            }

            ctx.assets.open("ircodes.txt").bufferedReader().useLines { lines ->
                for (raw in lines) {
                    if (raw.isBlank()) continue
                    val p = raw.split("\t")
                    when (p[0]) {
                        "RECV" -> receiverName = p.getOrElse(1) { "Receiver" }
                        "S"    -> receiver.add(Sig(p[1], p[2].toInt(), parse(p[3])))
                        "CS"   -> { flush(); curName = p[1]; curMap = LinkedHashMap() }
                        "K"    -> curMap?.put(p[1], Sig(p[1], p[2].toInt(), parse(p[3])))
                        "SCAN" -> tvPowerScan.add(Sig(p[1], p[2].toInt(), parse(p[3])))
                    }
                }
            }
            flush()
            loaded = true
        }
    }

    private fun parse(csv: String): IntArray {
        val parts = csv.split(",")
        val a = IntArray(parts.size)
        for (i in parts.indices) a[i] = parts[i].toInt()
        return a
    }
}
