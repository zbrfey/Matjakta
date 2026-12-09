# Keep the JavaScript bridge methods called from the web app.
-keepclassmembers class no.matjakta.app.MainActivity$AndroidBridge {
    @android.webkit.JavascriptInterface <methods>;
}
