plugins {
    kotlin("jvm") version "2.4.21"
    application
}
repositories { mavenCentral() }
kotlin { jvmToolchain(17) }
dependencies {
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-core:1.11.0")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-test:1.11.0")
    implementation("io.github.resilience4j:resilience4j-kotlin:2.4.0")
    implementation("io.github.resilience4j:resilience4j-circuitbreaker:2.4.0")
    implementation("io.github.resilience4j:resilience4j-retry:2.4.0")
    implementation("io.ktor:ktor-client-mock:3.6.0")
}
application { mainClass.set("ResilienceLabKt") }
dependencyLocking { lockAllConfigurations() }
