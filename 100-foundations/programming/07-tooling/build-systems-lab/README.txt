Build-systems companion lab

Requires GNU Make and a JDK supported by the pinned Gradle 9.0.0 wrapper. The [Gradle 9.0.0 compatibility matrix](https://docs.gradle.org/9.0.0/userguide/compatibility.html) lists JVM 17 through 24 for running Gradle. The wrapper properties pin the binary distribution and its [official SHA-256 digest](https://services.gradle.org/distributions/gradle-9.0.0-bin.zip.sha256). This project was validated with GNU Make 3.81 and Oracle Java SE 17.0.12.

Make demonstration (from this directory):
  make clean
  make all
  make -q all
  make all

The first make creates build/message.txt; make -q exits 0 when the declared result is current. The second make should not need the copy recipe. Edit src/message.txt and run make all again to rebuild the output. The Python test creates an isolated temporary copy so it does not alter this sample.

Gradle demonstration:
  ./gradlew copyDocs --configuration-cache --no-daemon
  ./gradlew copyDocs --configuration-cache --no-daemon

The first run writes build/docs/example.md and stores configuration state. The second may reuse configuration state and will report the Copy task as up-to-date. These checks validate only this small example; they are not a performance benchmark, a proof of hermeticity, or a remote-cache integration test.

Run the Make behavior checks with:
  python3 test_make_incremental.py

The test expects GNU Make and does not require third-party Python packages.
