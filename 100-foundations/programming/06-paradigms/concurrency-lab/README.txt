Concurrency companion lab

A small Kotlin/JVM project that demonstrates a coroutine semaphore bound and a mutex protecting shared state. Its tests verify bounded in-flight work, ordered results, concurrent deposits, invalid input and overflow without partially publishing state. The examples are teaching models, not a service scheduler or production ledger.

Requirements: JDK 17 through 24 for the pinned Gradle 9.0.0 wrapper.

From this directory run:
  ./gradlew test --console plain

Pinned direct dependencies: Gradle 9.0.0, Kotlin Gradle plugin 2.3.21, kotlinx.coroutines 1.11.0 and JUnit Jupiter 6.1.3.
