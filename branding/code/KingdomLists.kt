/*
 * Kingdom Chat: shared checklists from the + menu.
 * Makes a list on Kingdom Lists (lists.kingdom-life-ministry.com) and posts its link in the chat.
 */

package im.vector.app.features.attachments

import android.content.Context
import android.text.InputType
import android.view.Gravity
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.Toast
import androidx.fragment.app.Fragment
import androidx.lifecycle.lifecycleScope
import com.google.android.material.dialog.MaterialAlertDialogBuilder
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import org.matrix.android.sdk.api.session.Session
import java.net.HttpURLConnection
import java.net.URL

object KingdomLists {
    private const val BASE = "https://lists.kingdom-life-ministry.com"
    private const val PREFS = "kingdom_chat"
    private const val KEY_SESSION = "lists_session"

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
