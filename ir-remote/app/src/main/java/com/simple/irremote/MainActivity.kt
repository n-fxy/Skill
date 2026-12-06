package com.simple.irremote

import android.content.Context
import android.graphics.Color
import android.graphics.Typeface
import android.hardware.ConsumerIrManager
import android.os.Bundle
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.*
import androidx.appcompat.app.AppCompatActivity

class MainActivity : AppCompatActivity() {

    private var ir: ConsumerIrManager? = null
    private var hasIr = false
    private var tvCodesetIndex = 0
    private var scanning = false

    private lateinit var statusView: TextView
    private lateinit var receiverView: View
    private lateinit var tvView: View

    private val accent = Color.parseColor("#FF7A00")
    private val panel = Color.parseColor("#1C1C22")
    private val btnBg = Color.parseColor("#2A2A33")
    private val bg = Color.parseColor("#111115")

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        IrCodes.load(this)
        ir = getSystemService(Context.CONSUMER_IR_SERVICE) as? ConsumerIrManager
        hasIr = ir?.hasIrEmitter() == true

        val scroll = ScrollView(this).apply { setBackgroundColor(bg) }
        val root = col().apply { setPadding(dp(14), dp(18), dp(14), dp(28)) }
        scroll.addView(root)

        // Title
        root.addView(TextView(this).apply {
            text = "ریمۆت IR"
            setTextColor(Color.WHITE); textSize = 24f
            typeface = Typeface.DEFAULT_BOLD; gravity = Gravity.CENTER
        })
        root.addView(TextView(this).apply {
            text = "StarMax Receiver  +  BOSH TV"
            setTextColor(accent); textSize = 13f; gravity = Gravity.CENTER
            setPadding(0, dp(2), 0, dp(10))
        })

        // IR status
        statusView = TextView(this).apply {
            textSize = 13f; gravity = Gravity.CENTER
            setPadding(dp(10), dp(10), dp(10), dp(10))
        }
        refreshStatus()
        root.addView(statusView)

        // Mode switch
        val modeRow = row()
        val btnRecv = tab("📡 ریسیڤەر")
        val btnTv = tab("📺 تەلەڤزیۆن")
        modeRow.addView(btnRecv); modeRow.addView(btnTv)
        root.addView(modeRow)

        receiverView = buildReceiver()
        tvView = buildTv()
        root.addView(receiverView)
        root.addView(tvView)

        fun show(recv: Boolean) {
            receiverView.visibility = if (recv) View.VISIBLE else View.GONE
            tvView.visibility = if (recv) View.GONE else View.VISIBLE
            btnRecv.setBackgroundColor(if (recv) accent else btnBg)
            btnTv.setBackgroundColor(if (recv) btnBg else accent)
        }
        btnRecv.setOnClickListener { show(true) }
        btnTv.setOnClickListener { show(false) }
        show(true)

        setContentView(scroll)
    }

    // ---------- Receiver screen (full StarMax remote) ----------
    private fun buildReceiver(): View {
        val c = col().apply {
            setBackgroundColor(panel); setPadding(dp(10), dp(12), dp(10), dp(12))
            (layoutParams as? LinearLayout.LayoutParams)?.topMargin = dp(10)
        }
        c.addView(sectionTitle("ریمۆتا ${IrCodes.receiverName}"))
        var r: LinearLayout? = null
        IrCodes.receiver.forEachIndexed { i, s ->
            if (i % 3 == 0) { r = row(); c.addView(r) }
            r!!.addView(keyButton(s.label) { tx(s) })
        }
        return c
    }

    // ---------- TV screen (universal, pick a codeset) ----------
    private fun buildTv(): View {
        val c = col().apply {
            setBackgroundColor(panel); setPadding(dp(10), dp(12), dp(10), dp(12))
            (layoutParams as? LinearLayout.LayoutParams)?.topMargin = dp(10)
            visibility = View.GONE
        }
        c.addView(sectionTitle("تەلەڤزیۆن (BOSH) — codeset هەلبژێرە"))

        val names = IrCodes.tvCodesets.map { it.name }
        val spinner = Spinner(this).apply {
            adapter = ArrayAdapter(this@MainActivity,
                android.R.layout.simple_spinner_dropdown_item, names)
            onItemSelectedListener = object : AdapterView.OnItemSelectedListener {
                override fun onItemSelected(p: AdapterView<*>?, v: View?, pos: Int, id: Long) {
                    tvCodesetIndex = pos
                }
                override fun onNothingSelected(p: AdapterView<*>?) {}
            }
        }
        c.addView(spinner)

        c.addView(TextView(this).apply {
            text = "نزانی کیژان؟ دوگما «Power Scan» بکرە، بەرێ تەلەفۆنی بدە TVی. دەمێ TV ڤەمرت/ڤەکەت، ئەو مارکە هەلبژێرە."
            setTextColor(Color.parseColor("#AAAAAA")); textSize = 11f
            setPadding(dp(2), dp(6), dp(2), dp(6))
        })

        // Power scan
        val scanLabel = TextView(this).apply {
            setTextColor(accent); textSize = 12f; gravity = Gravity.CENTER
        }
        val scanBtn = bigButton("🔎 Power Scan (دیتنا کۆدی)") { startScan(scanLabel) }
        c.addView(scanBtn)
        c.addView(scanLabel)

        // Standard remote grid
        fun k(label: String, key: String): Button = keyButton(label) { txTv(key) }

        c.addView(row(k("⏻ Power", "POWER"), k("Source", "SOURCE"), k("Mute", "MUTE")))
        c.addView(row(k("Menu", "MENU"), k("OK", "OK"), k("Back", "BACK")))
        c.addView(row(space(), k("▲", "UP"), space()))
        c.addView(row(k("◀", "LEFT"), k("Home", "HOME"), k("▶", "RIGHT")))
        c.addView(row(space(), k("▼", "DOWN"), space()))
        c.addView(row(k("Vol +", "VOL_UP"), k("Info", "INFO"), k("Ch +", "CH_UP")))
        c.addView(row(k("Vol −", "VOL_DOWN"), space(), k("Ch −", "CH_DOWN")))
        c.addView(row(k("1", "N1"), k("2", "N2"), k("3", "N3")))
        c.addView(row(k("4", "N4"), k("5", "N5"), k("6", "N6")))
        c.addView(row(k("7", "N7"), k("8", "N8"), k("9", "N9")))
        c.addView(row(space(), k("0", "N0"), space()))
        return c
    }

    private fun startScan(label: TextView) {
        if (!hasIr) { toast("IR Blaster نینە"); return }
        if (scanning) return
        scanning = true
        Thread {
            for (s in IrCodes.tvPowerScan) {
                if (!scanning) break
                runOnUiThread { label.text = "تاقی دکەم: ${s.label}" }
                txRaw(s)
                try { Thread.sleep(600) } catch (_: InterruptedException) {}
            }
            runOnUiThread { label.text = "Scan تەواو بوو" }
            scanning = false
        }.start()
    }

    // ---------- transmit ----------
    private fun tx(s: IrCodes.Sig) { if (guard()) txRaw(s) }
    private fun txRaw(s: IrCodes.Sig) {
        try { ir?.transmit(s.freq, s.pattern) }
        catch (e: Exception) { runOnUiThread { toast("هەڵە: ${e.message}") } }
    }
    private fun txTv(key: String) {
        if (!guard()) return
        val s = IrCodes.tvCodesets[tvCodesetIndex].map[key]
        if (s == null) { toast("ئەڤ دوگمە د ڤی codeset دا نینە"); return }
        txRaw(s)
    }
    private fun guard(): Boolean {
        if (!hasIr) { toast("IR Blaster ل ڤی تەلەفۆنی نینە"); return false }
        return true
    }

    // ---------- UI helpers ----------
    private fun refreshStatus() {
        if (hasIr) {
            statusView.text = "✓ IR Blaster هەیە — ئامادەیە"
            statusView.setTextColor(Color.parseColor("#49D17A"))
        } else {
            statusView.text = "✗ IR Blaster ل ڤی تەلەفۆنی نینە.\nبەرنامە ناشێت سیگنالان بهنێریت."
            statusView.setTextColor(Color.parseColor("#FF6B6B"))
        }
    }

    private fun col() = LinearLayout(this).apply {
        orientation = LinearLayout.VERTICAL
        layoutParams = LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
    }

    private fun row(vararg views: View): LinearLayout {
        val r = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
        }
        for (v in views) r.addView(v)
        return r
    }

    private fun keyButton(text: String, onClick: () -> Unit): Button {
        return Button(this).apply {
            this.text = text
            isAllCaps = false
            setTextColor(Color.WHITE)
            textSize = 13f
            setBackgroundColor(btnBg)
            layoutParams = LinearLayout.LayoutParams(0,
                ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply { setMargins(dp(4), dp(4), dp(4), dp(4)) }
            setPadding(dp(4), dp(14), dp(4), dp(14))
            setOnClickListener { onClick() }
        }
    }

    private fun bigButton(text: String, onClick: () -> Unit): Button {
        return Button(this).apply {
            this.text = text; isAllCaps = false
            setTextColor(Color.WHITE); textSize = 14f
            setBackgroundColor(accent)
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
                .apply { setMargins(dp(4), dp(8), dp(4), dp(4)) }
            setPadding(dp(4), dp(14), dp(4), dp(14))
            setOnClickListener { onClick() }
        }
    }

    private fun tab(text: String): Button {
        return Button(this).apply {
            this.text = text; isAllCaps = false
            setTextColor(Color.WHITE); textSize = 14f
            typeface = Typeface.DEFAULT_BOLD
            layoutParams = LinearLayout.LayoutParams(0,
                ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply { setMargins(dp(4), dp(6), dp(4), dp(6)) }
            setPadding(dp(4), dp(14), dp(4), dp(14))
        }
    }

    private fun sectionTitle(text: String) = TextView(this).apply {
        this.text = text; setTextColor(accent); textSize = 14f
        typeface = Typeface.DEFAULT_BOLD
        setPadding(dp(2), dp(2), dp(2), dp(10))
    }

    private fun space() = View(this).apply {
        layoutParams = LinearLayout.LayoutParams(0, 1, 1f)
    }

    private fun dp(v: Int) = (v * resources.displayMetrics.density).toInt()
    private fun toast(m: String) = Toast.makeText(this, m, Toast.LENGTH_SHORT).show()
}
