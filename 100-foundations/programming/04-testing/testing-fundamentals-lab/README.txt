Testing Fundamentals companion lab

This small Kotlin/JVM project demonstrates exact example tests, boundary and
rounding cases, a component tested with a fake repository, and generated
property checks. The price model is intentionally limited to non-negative
amounts and an explicit half-up-to-the-nearest-cent policy; it is not a
currency/accounting library.

Requirements: JDK 17 through 24 for the pinned Gradle 9.0.0 wrapper.

Run all examples:
  ./gradlew test --console plain

The wrapper pins Gradle 9.0.0 and its published distribution SHA-256. The
build uses Kotlin Gradle plugin 2.3.21, JUnit 6.1.3, and Kotest 6.2.6.
