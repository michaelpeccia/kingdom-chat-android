/*
 * Kingdom Chat: shared checklists from the + menu.
 * Makes a list on Kingdom Lists (lists.kingdom-life-ministry.com) and posts its link in the chat.
 * The Lists button at the top of a chat shows every list shared in that chat, with your pinned ones first.
 */

package im.vector.app.features.attachments

import android.content.Context
import android.content.res.ColorStateList
import android.graphics.Color
import android.text.InputType
import android.text.TextUtils
import android.text.format.DateUtils
import android.view.Gravity
import android.view.View
import android.widget.EditText
import android.widget.ImageButton
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast
import androidx.appcompat.app.AlertDialog
import im.vector.app.R
import im.vector.app.core.utils.openUrlInChromeCustomTab
import androidx.fragment.app.Fragment
import androidx.lifecycle.lifecycleScope
import com.google.android.material.dialog.MaterialAlertDialogBuilder
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import org.matrix.android.sdk.api.session.Session
import org.matrix.android.sdk.api.session.room.timeline.Timeline
import org.matrix.android.sdk.api.session.room.timeline.TimelineSettings
import org.matrix.android.sdk.api.session.room.timeline.getLastMessageContent
import java.net.HttpURLConnection
import java.net.URL

object KingdomLists {
    private const val BASE = "https://lists.kingdom-life-ministry.com"
    private const val PREFS = "kingdom_chat"
    private const val KEY_SESSION = "lists_session"

    /** Your pins, saved on the chat server for this room so they follow you to any phone. Only you see them. */
    private const val PIN_TYPE = "com.kingdomlifeministry.lists.pinned"
    private const val MAX_EVENTS = 3000
    private const val PAGE = 200
    private const val GOLD = 0xFFD9B45A.toInt()
    private val LINK = Regex("""https?://lists\.kingdom-life-ministry\.com/l/([A-Za-z0-9_-]+)""")

    private data class SharedList(val id: String, val title: String, val sharedBy: String?, val time: Long)

    // ---------- Lists button: every list shared in this chat ----------

    fun showRoomLists(fragment: Fragment, session: Session, roomId: String) {
        val context = fragment.requireContext()
        val room = session.roomService().getRoom(roomId) ?: return
        val pad = dp(context, 20)
        val loading = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(pad, pad, pad, pad / 2)
            addView(ProgressBar(context))
            addView(TextView(context).apply {
                text = "Finding lists in this chat..."
                setPadding(pad, 0, 0, 0)
            })
        }
        val waitDialog = MaterialAlertDialogBuilder(context)
                .setTitle("Lists")
                .setView(loading)
                .setNegativeButton("Cancel", null)
                .show()
        fragment.viewLifecycleOwner.lifecycleScope.launch {
            val found = withContext(Dispatchers.IO) {
                runCatching { findLists(room) }.getOrDefault(emptyList())
            }
            if (!waitDialog.isShowing) return@launch
            waitDialog.dismiss()
            val pins = readPins(room).toMutableList()
            showListsDialog(fragment, session, roomId, found, pins)
        }
    }

    /** Reads back through this chat on the phone (messages are decrypted here, never on the server). */
    private suspend fun findLists(room: org.matrix.android.sdk.api.session.room.Room): List<SharedList> {
        val timeline = room.timelineService().createTimeline(
                null, TimelineSettings(initialSize = PAGE, buildReadReceipts = false)
        )
        try {
            timeline.start()
            var loaded = 0
            while (loaded < MAX_EVENTS && timeline.hasMoreToLoad(Timeline.Direction.BACKWARDS)) {
                val page = timeline.awaitPaginate(Timeline.Direction.BACKWARDS, PAGE)
                if (page.isEmpty()) break
                loaded += page.size
            }
            delay(800) // give the newest pages a moment to finish decrypting
            val byId = LinkedHashMap<String, SharedList>()
            for (event in timeline.getSnapshot()) {
                if (event.root.isRedacted()) continue
                val body = event.getLastMessageContent()?.body ?: continue
                val time = event.root.originServerTs ?: 0L
                for (match in LINK.findAll(body)) {
                    val id = match.groupValues[1]
                    val old = byId[id]
                    if (old == null || time > old.time) {
                        byId[id] = SharedList(id, titleFrom(body, match.range.first), event.senderInfo.disambiguatedDisplayName, time)
                    }
                }
            }
            return byId.values.sortedByDescending { it.time }
        } finally {
            timeline.dispose()
        }
    }

    private fun titleFrom(body: String, linkStart: Int): String {
        val before = body.substring(0, linkStart).lines().map { it.trim() }.filter { it.isNotEmpty() }
        val line = before.firstOrNull { !it.startsWith("Tap to open", ignoreCase = true) }
                ?.removePrefix("📝")?.trim()?.trimEnd(':')
        return if (line.isNullOrEmpty()) "Shared list" else line.take(80)
    }

    private fun readPins(room: org.matrix.android.sdk.api.session.room.Room): List<SharedList> {
        val raw = room.roomAccountDataService().getAccountDataEvent(PIN_TYPE)?.content?.get("pinned") as? List<*> ?: return emptyList()
        return raw.mapNotNull { item ->
            val m = item as? Map<*, *> ?: return@mapNotNull null
            val id = m["id"] as? String ?: return@mapNotNull null
            SharedList(id, (m["title"] as? String) ?: "Shared list", null, 0L)
        }
    }

    private fun savePins(fragment: Fragment, session: Session, roomId: String, pins: List<SharedList>) {
        val content = mapOf("pinned" to pins.map { mapOf("id" to it.id, "title" to it.title) })
        val appContext = fragment.requireContext().applicationContext
        fragment.lifecycleScope.launch {
            val ok = runCatching {
                session.roomService().getRoom(roomId)?.roomAccountDataService()?.updateAccountData(PIN_TYPE, content)
            }.isSuccess
            if (!ok) Toast.makeText(appContext, "Couldn't save the pin. Check your internet.", Toast.LENGTH_LONG).show()
        }
    }

    private fun showListsDialog(fragment: Fragment, session: Session, roomId: String, found: List<SharedList>, pins: MutableList<SharedList>) {
        val context = fragment.requireContext()
        val pad = dp(context, 20)
        val box = LinearLayout(context).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(pad / 2, pad / 4, pad / 2, 0)
        }
        lateinit var dialog: AlertDialog

        fun render() {
            box.removeAllViews()
            val pinnedIds = pins.map { it.id }.toSet()
            val foundById = found.associateBy { it.id }
            // Pinned first (newest pin on top), then the rest, newest first
            val pinned = pins.reversed().map { pin -> foundById[pin.id]?.copy(title = pin.title) ?: pin }
            val rest = found.filter { it.id !in pinnedIds }
            if (pinned.isEmpty() && rest.isEmpty()) {
                box.addView(TextView(context).apply {
                    text = "No lists in this chat yet.\nTap New list to make one."
                    setPadding(pad / 2, pad / 2, pad / 2, pad / 2)
                })
                return
            }
            if (pinned.isNotEmpty()) box.addView(header(context, "PINNED"))
            pinned.forEach { box.addView(row(context, it, true, { open(context, it); dialog.dismiss() }) {
                pins.removeAll { p -> p.id == it.id }
                savePins(fragment, session, roomId, pins)
                render()
            }) }
            if (rest.isNotEmpty()) {
                if (pinned.isNotEmpty()) box.addView(header(context, "MORE LISTS IN THIS CHAT"))
                rest.forEach { box.addView(row(context, it, false, { open(context, it); dialog.dismiss() }) {
                    pins.add(SharedList(it.id, it.title, null, 0L))
                    savePins(fragment, session, roomId, pins)
                    render()
                }) }
            }
        }

        render()
        dialog = MaterialAlertDialogBuilder(context)
                .setTitle("Lists")
                .setView(ScrollView(context).apply { addView(box) })
                .setNegativeButton("Close", null)
                .setPositiveButton("New list") { _, _ -> showCreateDialog(fragment, session, roomId) }
                .show()
    }

    private fun header(context: Context, label: String) = TextView(context).apply {
        text = label
        textSize = 12f
        letterSpacing = 0.08f
        setTextColor(GOLD)
        setPadding(dp(context, 10), dp(context, 12), dp(context, 10), dp(context, 4))
    }

    private fun row(context: Context, list: SharedList, pinned: Boolean, onOpen: () -> Unit, onStar: () -> Unit): View {
        val texts = LinearLayout(context).apply {
            orientation = LinearLayout.VERTICAL
            layoutParams = LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f)
            addView(TextView(context).apply {
                text = "📝 " + list.title
                textSize = 16f
                maxLines = 2
                ellipsize = TextUtils.TruncateAt.END
            })
            val sub = listOfNotNull(
                    list.sharedBy?.let { "Shared by $it" },
                    list.time.takeIf { it > 0 }?.let { DateUtils.getRelativeTimeSpanString(it).toString() }
            ).joinToString(" · ")
            if (sub.isNotEmpty()) addView(TextView(context).apply {
                text = sub
                textSize = 13f
                alpha = 0.65f
            })
        }
        val star = ImageButton(context).apply {
            setImageResource(if (pinned) R.drawable.ic_kingdom_star_filled else R.drawable.ic_kingdom_star_outline)
            imageTintList = ColorStateList.valueOf(if (pinned) GOLD else Color.GRAY)
            setBackgroundResource(android.R.drawable.list_selector_background)
            contentDescription = if (pinned) "Unpin" else "Pin to top"
            val s = dp(context, 44)
            layoutParams = LinearLayout.LayoutParams(s, s)
            setOnClickListener { onStar() }
        }
        return LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(dp(context, 10), dp(context, 8), 0, dp(context, 8))
            isClickable = true
            val ta = context.obtainStyledAttributes(intArrayOf(android.R.attr.selectableItemBackground))
            background = ta.getDrawable(0)
            ta.recycle()
            setOnClickListener { onOpen() }
            addView(texts)
            addView(star)
        }
    }

    private fun open(context: Context, list: SharedList) {
        openUrlInChromeCustomTab(context, null, "$BASE/l/${list.id}")
    }

    private fun dp(context: Context, v: Int) = (v * context.resources.displayMetrics.density).toInt()

    // ---------- + menu: make a new list ----------

    fun showCreateDialog(fragment: Fragment, session: Session, roomId: String) {
        val context = fragment.requireContext()
        val pad = (20 * context.resources.displayMetrics.density).toInt()
        val titleInput = EditText(context).apply {
            hint = "Title, like Shopping list"
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_CAP_SENTENCES
            maxLines = 1
        }
        val itemsInput = EditText(context).apply {
            hint = "Items, one per line"
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_MULTI_LINE or InputType.TYPE_TEXT_FLAG_CAP_SENTENCES
            minLines = 4
            gravity = Gravity.TOP or Gravity.START
        }
        val box = LinearLayout(context).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(pad, pad / 2, pad, 0)
            addView(titleInput)
            addView(itemsInput)
        }
        MaterialAlertDialogBuilder(context)
                .setTitle("New checklist")
                .setView(box)
                .setNegativeButton("Cancel", null)
                .setPositiveButton("Create and send") { _, _ ->
                    val listTitle = titleInput.text.toString().trim().ifEmpty { "Shopping list" }
                    val listItems = itemsInput.text.toString().lines().map { it.trim() }.filter { it.isNotEmpty() }
                    createAndSend(fragment, session, roomId, listTitle, listItems)
                }
                .show()
    }

    private fun createAndSend(fragment: Fragment, session: Session, roomId: String, listTitle: String, listItems: List<String>) {
        val appContext = fragment.requireContext().applicationContext
        fragment.lifecycleScope.launch {
            val listId = withContext(Dispatchers.IO) {
                runCatching { createList(appContext, session, listTitle, listItems) }.getOrNull()
            }
            if (listId == null) {
                Toast.makeText(appContext, "Couldn't make the list. Check your internet and try again.", Toast.LENGTH_LONG).show()
                return@launch
            }
            session.roomService().getRoom(roomId)?.sendService()?.sendTextMessage(
                    "📝 $listTitle\nTap to open the list and check things off:\n$BASE/l/$listId"
            )
        }
    }

    private fun createList(context: Context, session: Session, listTitle: String, listItems: List<String>): String {
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        var token = prefs.getString(KEY_SESSION, null) ?: newSession(context, session)
        val body = JSONObject().put("title", listTitle).put("items", JSONArray(listItems)).toString()
        var result = post("/api/lists", body, token)
        if (result.first == 401) {
            token = newSession(context, session)
            result = post("/api/lists", body, token)
        }
        if (result.first != 200) throw IllegalStateException("Kingdom Lists answered ${result.first}")
        return JSONObject(result.second).getString("id")
    }

    /** Proves who you are to Kingdom Lists with your chat sign-in. Kingdom Lists does not keep it. */
    private fun newSession(context: Context, session: Session): String {
        val body = JSONObject().put("access_token", session.sessionParams.credentials.accessToken).toString()
        val result = post("/api/session", body, null)
        if (result.first != 200) throw IllegalStateException("Kingdom Lists sign-in answered ${result.first}")
        val token = JSONObject(result.second).getString("session")
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putString(KEY_SESSION, token).apply()
        return token
    }

    private fun post(path: String, body: String, token: String?): Pair<Int, String> {
        val conn = URL(BASE + path).openConnection() as HttpURLConnection
        try {
            conn.requestMethod = "POST"
            conn.connectTimeout = 15_000
            conn.readTimeout = 15_000
            conn.doOutput = true
            conn.setRequestProperty("Content-Type", "application/json")
            conn.setRequestProperty("User-Agent", "KingdomChat-Android")
            if (token != null) conn.setRequestProperty("Authorization", "Bearer $token")
            conn.outputStream.use { it.write(body.toByteArray(Charsets.UTF_8)) }
            val code = conn.responseCode
            val stream = if (code in 200..299) conn.inputStream else conn.errorStream
            val text = stream?.bufferedReader()?.use { it.readText() } ?: ""
            return Pair(code, text)
        } finally {
            conn.disconnect()
        }
    }
}
