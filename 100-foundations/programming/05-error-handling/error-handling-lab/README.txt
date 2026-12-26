Error Handling companion lab

A small Kotlin/JVM project for two explicit domain outcomes (invalid and
already-used email), exhaustive sealed when handling, narrowly translated
file I/O failures, and preserving cancellation from suspend work. The email
example only demonstrates a result contract; it is not production validation
or a race-safe uniqueness implementation.

Requirements: JDK 17 through 24 for the pinned Gradle 9.0.0 wrapper.

From this directory run:
  ./gradlew test --console plain

Pinned build: Gradle 9.0.0, Kotlin Gradle plugin 2.3.21, JUnit 6.1.3,
and kotlinx.coroutines 1.11.0.
