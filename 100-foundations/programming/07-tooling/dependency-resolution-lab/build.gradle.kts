plugins {
    java
}

repositories {
    maven {
        name = "localFixtures"
        url = uri(layout.projectDirectory.dir("repository"))
    }
}

dependencies {
    runtimeOnly("org.example:alpha:1.0")
    runtimeOnly("org.example:beta:1.0")
}

dependencyLocking {
    lockAllConfigurations()
}
