plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

val webUrl = providers.gradleProperty("appWebUrl")
    .orElse(providers.environmentVariable("APP_WEB_URL"))
    .orElse("https://saude-mais-voce.streamlit.app")
    .get()

android {
    namespace = "com.saudemaisvoce.app"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.saudemaisvoce.app"
        minSdk = 24
        targetSdk = 35
        versionCode = 1
        versionName = "1.0.0"
        buildConfigField("String", "APP_WEB_URL", "\"$webUrl\"")
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }

    buildFeatures {
        buildConfig = true
    }
}
