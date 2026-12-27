package no.matjakta.app

import android.Manifest
import android.annotation.SuppressLint
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.os.Build
import android.os.Bundle
import android.webkit.JavascriptInterface
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebSettings
import android.webkit.WebView
import android.view.ViewGroup.LayoutParams.MATCH_PARENT
import android.widget.FrameLayout
import androidx.activity.ComponentActivity
import androidx.activity.OnBackPressedCallback
import androidx.activity.SystemBarStyle
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.content.ContextCompat
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.updatePadding
import androidx.webkit.WebResourceErrorCompat
import androidx.webkit.WebViewAssetLoader
import androidx.webkit.WebViewClientCompat
import com.google.firebase.messaging.FirebaseMessaging

/**
 * Hosts the Matjakta web app (bundled under assets/www) in a WebView.
 *
 * The app is served from https://appassets.androidplatform.net so it gets a real
 * https origin (localStorage, fetch and relative URLs behave like the hosted site)
 * without needing a server. Native extras: the system share sheet for the
 * shopping list, and the back button driving the web app's own history.
 */
class MainActivity : ComponentActivity() {

    private lateinit var webView: WebView
    private val prefs by lazy { getSharedPreferences("matjakta_native", Context.MODE_PRIVATE) }

    private val requestNotifPermission = registerForActivityResult(
        ActivityResultContracts.RequestPermission(),
    ) { granted ->
        applyNotificationSubscription(granted)
        notifyWebNotifications(granted)
    }

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        enableEdgeToEdge(
            statusBarStyle = SystemBarStyle.light(Color.WHITE, Color.WHITE),
            navigationBarStyle = SystemBarStyle.light(Color.WHITE, Color.WHITE),
        )
        super.onCreate(savedInstanceState)
        MatjaktaMessagingService.ensureNotificationChannel(this)

        val assetLoader = WebViewAssetLoader.Builder()
            .addPathHandler("/assets/", WebViewAssetLoader.AssetsPathHandler(this))
            .build()

        webView = WebView(this).apply {
            setBackgroundColor(Color.WHITE)
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.cacheMode = WebSettings.LOAD_DEFAULT
            // The flyer reader does its own pinch-zoom in JavaScript.
            settings.setSupportZoom(false)
            settings.builtInZoomControls = false
            // Only our bundled files are loaded; no file:// or content:// access needed.
            settings.allowFileAccess = false
            settings.allowContentAccess = false
            webViewClient = AppWebViewClient(assetLoader)
            // Without a WebChromeClient the WebView silently cancels JS confirm()/alert() dialogs.
            webChromeClient = WebChromeClient()
            addJavascriptInterface(AndroidBridge(), "MatjaktaAndroid")
        }

        // Edge-to-edge: keep the page clear of the status and navigation bars. A WebView
        // ignores its own padding, so the insets are applied to a plain container around it.
        val container = FrameLayout(this).apply {
            setBackgroundColor(Color.WHITE)
            addView(webView, FrameLayout.LayoutParams(MATCH_PARENT, MATCH_PARENT))
        }
        ViewCompat.setOnApplyWindowInsetsListener(container) { view, insets ->
            val bars = insets.getInsets(WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.displayCutout())
            view.updatePadding(left = bars.left, top = bars.top, right = bars.right, bottom = bars.bottom)
            WindowInsetsCompat.CONSUMED
        }
        setContentView(container)

        // The web app pushes a history entry for every open popup/reader/sheet and for
        // non-home tabs, so Back steps through those before leaving the app.
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                if (webView.canGoBack()) {
                    webView.goBack()
                } else {
                    isEnabled = false
                    onBackPressedDispatcher.onBackPressed()
                }
            }
        })

        if (savedInstanceState != null) {
            webView.restoreState(savedInstanceState)
        } else {
            webView.loadUrl(HOSTED_URL)
        }
        initDefaultNotifications()
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        // Reload hosted flyers when opened from a push notification.
        if (::webView.isInitialized) {
            webView.loadUrl(HOSTED_URL)
        }
    }

    override fun onSaveInstanceState(outState: Bundle) {
        super.onSaveInstanceState(outState)
        webView.saveState(outState)
    }

    override fun onDestroy() {
        webView.destroy()
        super.onDestroy()
    }

    private inner class AppWebViewClient(
        private val assetLoader: WebViewAssetLoader,
    ) : WebViewClientCompat() {
        override fun shouldInterceptRequest(view: WebView, request: WebResourceRequest): WebResourceResponse? =
            if (request.url.host == WebViewAssetLoader.DEFAULT_DOMAIN) {
                assetLoader.shouldInterceptRequest(request.url)
            } else {
                null
            }

        // Keep hosted Matjakta pages and offline bundled pages in the WebView; open external links in browser.
        override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
            val host = request.url.host
            val path = request.url.path ?: ""
            if (host == WebViewAssetLoader.DEFAULT_DOMAIN) return false
            if (host == HOSTED_HOST && path.startsWith(HOSTED_PATH_PREFIX)) return false
            runCatching { startActivity(Intent(Intent.ACTION_VIEW, request.url)) }
            return true
        }

        // Fall back to the APK-bundled offline copy if the hosted site is unreachable.
        override fun onReceivedError(view: WebView, request: WebResourceRequest, error: WebResourceErrorCompat) {
            if (request.isForMainFrame && request.url.host == HOSTED_HOST) {
                view.loadUrl(OFFLINE_URL)
            }
        }

        override fun onReceivedHttpError(
            view: WebView,
            request: WebResourceRequest,
            errorResponse: WebResourceResponse,
        ) {
            if (request.isForMainFrame && request.url.host == HOSTED_HOST && errorResponse.statusCode >= 500) {
                view.loadUrl(OFFLINE_URL)
            }
        }
    }

    private fun hasNotificationPermission(): Boolean =
        Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU ||
            ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED

    private fun initDefaultNotifications() {
        // Default notifications ON for new installs (while respecting explicit opt-out).
        if (!prefs.contains(PREF_NOTIF_ENABLED)) {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU && !hasNotificationPermission()) {
                requestNotifPermission.launch(Manifest.permission.POST_NOTIFICATIONS)
            } else {
                applyNotificationSubscription(true)
            }
        } else if (prefs.getBoolean(PREF_NOTIF_ENABLED, true) && hasNotificationPermission()) {
            applyNotificationSubscription(true)
        }
    }

    private fun applyNotificationSubscription(enabled: Boolean) {
        prefs.edit().putBoolean(PREF_NOTIF_ENABLED, enabled).apply()
        val fcm = FirebaseMessaging.getInstance()
        val region = prefs.getString(PREF_REGION, "ost") ?: "ost"
        if (enabled) {
            fcm.subscribeToTopic(TOPIC_WEEKLY)
            for (r in ALL_REGIONS) {
                if (r == region) fcm.subscribeToTopic("region_$r")
                else fcm.unsubscribeFromTopic("region_$r")
            }
        } else {
            fcm.unsubscribeFromTopic(TOPIC_WEEKLY)
            for (r in ALL_REGIONS) fcm.unsubscribeFromTopic("region_$r")
        }
    }

    private fun notifyWebNotifications(enabled: Boolean) {
        runOnUiThread {
            if (::webView.isInitialized) {
                webView.evaluateJavascript("window.MatjaktaNotificationsChanged?.($enabled)", null)
            }
        }
    }

    /** Called from the web app as `window.MatjaktaAndroid.*`. */
    inner class AndroidBridge {
        @JavascriptInterface
        fun share(title: String, text: String) {
            runOnUiThread {
                val send = Intent(Intent.ACTION_SEND).apply {
                    type = "text/plain"
                    putExtra(Intent.EXTRA_SUBJECT, title)
                    putExtra(Intent.EXTRA_TEXT, text)
                }
                startActivity(Intent.createChooser(send, getString(R.string.share_list)))
            }
        }

        @JavascriptInterface
        fun notificationsEnabled(): Boolean =
            prefs.getBoolean(PREF_NOTIF_ENABLED, false) && hasNotificationPermission()

        @JavascriptInterface
        fun setNotifications(enabled: Boolean) {
            runOnUiThread {
                if (enabled && Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU && !hasNotificationPermission()) {
                    requestNotifPermission.launch(Manifest.permission.POST_NOTIFICATIONS)
                } else {
                    applyNotificationSubscription(enabled)
                    notifyWebNotifications(enabled)
                }
            }
        }

        @JavascriptInterface
        fun setRegion(regionId: String) {
            val clean = if (regionId in ALL_REGIONS) regionId else "ost"
            prefs.edit().putString(PREF_REGION, clean).apply()
            if (notificationsEnabled()) {
                applyNotificationSubscription(true)
            }
        }
    }

    private companion object {
        const val HOSTED_HOST = "zbrfey.github.io"
        const val HOSTED_PATH_PREFIX = "/Matjakta"
        const val HOSTED_URL = "https://$HOSTED_HOST$HOSTED_PATH_PREFIX/"
        const val OFFLINE_URL = "https://" + WebViewAssetLoader.DEFAULT_DOMAIN + "/assets/www/index.html"
        const val PREF_NOTIF_ENABLED = "notif_enabled"
        const val PREF_REGION = "region"
        const val TOPIC_WEEKLY = "weekly_flyers"
        val ALL_REGIONS = listOf("ost", "sor", "vest", "midt", "nord")
    }
}
