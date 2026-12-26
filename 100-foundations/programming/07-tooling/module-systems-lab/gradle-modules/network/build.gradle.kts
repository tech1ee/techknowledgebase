plugins { kotlin("jvm"); `java-library` }

dependencies {
    api(project(":model"))
    implementation(project(":codec"))
}
