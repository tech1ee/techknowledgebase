# App Components Lab

A minimal Java Android app that demonstrates the manifest, a system-launched launcher activity, an internal activity declared as non-exported, and an explicit in-app Intent carrying a small identifier. It deliberately does not treat an Activity as a process or a durable store.

## Build and run

From this directory, use a JDK 17 installation, Android SDK 36, and the included Gradle 8.13 wrapper:

```sh
ANDROID_HOME="${ANDROID_HOME:-$HOME/Library/Android/sdk}" ./gradlew :app:assembleDebug
```

This creates `app/build/outputs/apk/debug/app-debug.apk`. Install it on a compatible emulator or device to try the button. The chapter's build check compiles and packages the app but does not claim runtime/device execution. On the first build, Gradle may download the wrapper distribution and Android Gradle Plugin/dependencies from the declared public repositories.
