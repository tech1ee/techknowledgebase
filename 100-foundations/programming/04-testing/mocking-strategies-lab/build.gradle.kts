// build.gradle.kts
plugins {
    kotlin("jvm") version "2.3.21"
}

repositories { mavenCentral() }

dependencies {
    testImplementation("io.mockk:mockk:1.14.11")
    testImplementation("org.jetbrains.kotlinx:kotlinx-coroutines-test:1.11.0")
}

tasks.register<JavaExec>("runStandardLibraryExamples") {
    dependsOn(tasks.testClasses)
    classpath = sourceSets["test"].runtimeClasspath
    mainClass.set("MockingStrategiesExamplesKt")
}

tasks.register<JavaExec>("runMockingStrategiesExamples") {
    dependsOn(tasks.testClasses)
    classpath = sourceSets["test"].runtimeClasspath
    mainClass.set("MockKStrategiesExamplesKt")
}
