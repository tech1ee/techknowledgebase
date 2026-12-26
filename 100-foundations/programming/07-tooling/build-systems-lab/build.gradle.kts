plugins {
    base
}

tasks.register<Copy>("copyDocs") {
    from(layout.projectDirectory.dir("src/docs"))
    into(layout.buildDirectory.dir("docs"))
    include("**/*.md")
}
