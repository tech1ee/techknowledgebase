apply(plugin = "com.android.application")

configure<com.android.build.gradle.AppExtension> {
    namespace = "com.example.appcomponents"
    compileSdkVersion(36)

    defaultConfig {
        applicationId = "com.example.appcomponents"
        minSdk = 26
        targetSdk = 36
        versionCode = 1
        versionName = "1.0"
    }
}
