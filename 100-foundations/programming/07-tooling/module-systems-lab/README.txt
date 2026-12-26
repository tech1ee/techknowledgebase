# Module boundaries lab

This local lab demonstrates two different mechanisms without external libraries:

- The Gradle/Kotlin multi-project build makes `:model` a transitive compile dependency of `:network` through `api`, keeps `:codec` on `:network`'s implementation side, and uses Kotlin `internal` inside the `:network` compilation module.
- The Java 17 project exports `com.example.core.api` while leaving `com.example.core.impl` unexported from its JPMS module.

Run the checks from this directory:

```bash
python3 -m unittest -v test_module_boundaries.py
```

The tests copy the sample to temporary directories. They verify one successful Gradle consumer build, expected compilation failures when Kotlin `internal` is crossed or a transitive API dependency is changed to `implementation`, one successful JPMS API compilation/run, and the expected JPMS error for importing an unexported package. Failures are assertions in isolated negative examples; they are not failures of the lab.

The wrapper pins Gradle 9.0.0 and its distribution digest. The Kotlin plugin is 2.3.21; Java/Kotlin bytecode targets JVM 17. The JPMS lab uses `javac` and `java` from the installed JDK. The examples establish these narrow local compile/runtime behaviors; they do not benchmark build performance, publish artifacts, demonstrate Android packaging, or make security claims about Kotlin `internal`.
