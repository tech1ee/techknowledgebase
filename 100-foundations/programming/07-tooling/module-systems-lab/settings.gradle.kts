pluginManagement {
    repositories { gradlePluginPortal() }
}
rootProject.name = "module-systems-lab"
include(":model", ":codec", ":network", ":app")
project(":model").projectDir = file("gradle-modules/model")
project(":codec").projectDir = file("gradle-modules/codec")
project(":network").projectDir = file("gradle-modules/network")
project(":app").projectDir = file("gradle-modules/app")
