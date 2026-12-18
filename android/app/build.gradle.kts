import org.jetbrains.kotlin.gradle.dsl.JvmTarget

plugins {
    // AGP 9 has built-in Kotlin; no separate kotlin-android plugin.
    alias(libs.plugins.android.application)
    alias(libs.plugins.google.services)
}

android {
    namespace = "no.matjakta.app"
    compileSdk = 37

    defaultConfig {
        applicationId = "no.matjakta.app"
        minSdk = 26
        targetSdk = 36
        versionCode = (project.findProperty("versionCode") as String?)?.toIntOrNull() ?: 1
        versionName = "0.1.0"
    }

    buildTypes {
        release {
            isMinifyEnabled = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
        }
        debug { versionNameSuffix = "-debug" }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    // Flyer page images are already compressed JPEGs; don't spend time re-compressing them.
    androidResources { noCompress += listOf("jpg", "jpeg", "png", "webp") }
}

kotlin {
    compilerOptions { jvmTarget.set(JvmTarget.JVM_17) }
}

// The web app is bundled from ../dist (made by `npm run build` in the repo root).
// PDFs are left out: a WebView can't display them and they'd add ~84 MB.
val webDist = rootProject.file("../dist")
val copyWebApp = tasks.register<Sync>("copyWebApp") {
    doFirst {
        check(webDist.resolve("index.html").exists()) {
            "Web build missing at $webDist – run `npm run build` in the Matjakta repo root first."
        }
    }
    from(webDist) { exclude("pdfs/**") }
    into(layout.projectDirectory.dir("src/main/assets/www"))
}
tasks.named("preBuild") { dependsOn(copyWebApp) }

dependencies {
    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.activity)
    implementation(libs.androidx.webkit)
    implementation(platform(libs.firebase.bom))
    implementation(libs.firebase.messaging)
    implementation(libs.firebase.analytics)
}
