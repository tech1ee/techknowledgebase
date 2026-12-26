Functional programming companion lab

This Kotlin/JVM project compiles every code block used as a verbatim example in the chapter. Sixteen named tests check composition order and numeric data flow, nullable policy, Maybe map/flatMap law examples, eager and lazy collection behavior, an incrementally requested Fibonacci prefix, scope-function results, inline callback use and Arrow typed validation. They are executable examples, not a proof of algebraic laws or a benchmark.

Requirements: JDK 17 through 24 according to the pinned Gradle 9.0.0 compatibility matrix; this lab was validated on Oracle JDK 17.0.12. The official Gradle distribution SHA-256 is 8fad3d78296ca518113f3d29016617c7f9367dc005f932bd9d93bf45ba46072b.

From this directory run:
  ./gradlew clean test --no-daemon

Pinned direct dependencies: Gradle 9.0.0, Kotlin Gradle plugin 2.3.21, Arrow Core 2.3.0 and JUnit Jupiter 6.1.3. Maven Central metadata was checked for publication; the local build log records the environment that successfully resolved them.
