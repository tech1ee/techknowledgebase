# TDD practice lab

This Kotlin/JVM project accompanies the vault chapter `tdd-practice.md`. It demonstrates an observable stack contract with JUnit and two discount properties with Kotest. The pinned dependencies make the example repeatable; check Kotlin, Gradle, and JDK compatibility before changing them.

From the vault root, run:

```sh
100-foundations/programming/04-testing/tdd-practice-lab/gradlew -p 100-foundations/programming/04-testing/tdd-practice-lab test
```

The Gradle wrapper downloads Gradle 9.0.0 on its first run and verifies it against the official SHA-256 checksum pinned in `gradle/wrapper/gradle-wrapper.properties`. Gradle 9.0 requires a JVM from 17 through 24 to run; the companion project was validated with Oracle JDK 17. The latest JDK is not necessarily supported by this Gradle version. The tests are examples, not a proof that every input or production integration is correct.
