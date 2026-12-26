Dependency resolution lab

This Gradle-only fixture uses a private, checked-in Maven-format repository; it needs no external artifacts. `alpha:1.0` requests `shared:1.0`; `beta:1.0` requests `shared:2.0`.

Run the graph report:
  ./gradlew dependencies --configuration runtimeClasspath --offline

Explain why the shared version was selected:
  ./gradlew dependencyInsight --dependency shared --configuration runtimeClasspath --offline

Write and inspect dependency lock state:
  ./gradlew dependencies --configuration runtimeClasspath --write-locks --offline
  cat gradle.lockfile
  ./gradlew dependencies --configuration runtimeClasspath --offline

The expected Gradle result selects `shared:2.0` by conflict resolution. The lock file records that selected graph. The repository metadata is deliberately synthetic: this demonstrates graph mechanics, not binary compatibility, real package security, Maven's implementation, or a recommendation to force the newest version in production. All Gradle commands use the checked-in wrapper, pinned Gradle 9.0.0, and a verified official distribution checksum.
