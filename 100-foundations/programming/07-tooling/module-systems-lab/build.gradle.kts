plugins {
    kotlin("jvm") version "2.3.21" apply false
}

allprojects {
    repositories { mavenCentral() }
}

subprojects {
    tasks.withType<org.jetbrains.kotlin.gradle.tasks.KotlinCompile>().configureEach {
        compilerOptions.jvmTarget.set(org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17)
    }
}
