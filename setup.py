import json, os, urllib.request

def get_json(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "SlimGround"})
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read().decode())
    except Exception:
        return None

yarn_data = get_json("https://meta.fabricmc.net/v2/versions/yarn/1.21.11")
loader_data = get_json("https://meta.fabricmc.net/v2/versions/loader")
fapi_data = get_json("https://api.modrinth.com/v2/project/fabric-api/version?game_versions=%5B%221.21.11%22%5D&loaders=%5B%22fabric%22%5D")
yarn = yarn_data[0]["version"] if yarn_data else "1.21.11+build.1"
loader = next((x["version"] for x in loader_data if x.get("stable")), "0.16.10") if loader_data else "0.16.10"
fapi = fapi_data[0]["version_number"] if fapi_data else "0.119.4+1.21.11"

FILES = {}
FILES["gradle.properties"] = f"""org.gradle.jvmargs=-Xmx2G
minecraft_version=1.21.11
yarn_mappings={yarn}
loader_version={loader}
fabric_version={fapi}
mod_version=1.0.0
maven_group=com.slimground
archives_base_name=slimground
"""
FILES["settings.gradle"] = r'''pluginManagement {
    repositories {
        maven { name = 'Fabric'; url = 'https://maven.fabricmc.net/' }
        mavenCentral()
        gradlePluginPortal()
    }
}
'''
FILES["build.gradle"] = r'''plugins {
    id 'fabric-loom' version '1.+'
    id 'maven-publish'
}
version = project.mod_version
group = project.maven_group
base { archivesName = project.archives_base_name }
repositories { mavenCentral() }
dependencies {
    minecraft "com.mojang:minecraft:${project.minecraft_version}"
    mappings "net.fabricmc:yarn:${project.yarn_mappings}:v2"
    modImplementation "net.fabricmc:fabric-loader:${project.loader_version}"
    modImplementation "net.fabricmc.fabric-api:fabric-api:${project.fabric_version}"
}
processResources {
    inputs.property "version", project.version
    filesMatching("fabric.mod.json") { expand "version": project.version }
}
java {
    sourceCompatibility = JavaVersion.VERSION_21
    targetCompatibility = JavaVersion.VERSION_21
}
tasks.withType(JavaCompile).configureEach {
    it.options.encoding = "UTF-8"
    it.options.release = 21
}
'''
FILES["src/main/resources/fabric.mod.json"] = r'''{
  "schemaVersion": 1,
  "id": "slimground",
  "version": "${version}",
  "name": "SlimGround",
  "description": "SlimGround client",
  "authors": ["SlimGround"],
  "environment": "client",
  "entrypoints": { "client": ["com.slimground.SlimGround"] },
  "mixins": ["slimground.mixins.json"],
  "depends": {
    "fabricloader": ">=0.16.0",
    "minecraft": "~1.21.11",
    "java": ">=21",
    "fabric-api": "*"
  }
}
'''
FILES["src/main/resources/slimground.mixins.json"] = r'''{
  "required": true,
  "package": "com.slimground.mixin",
  "compatibilityLevel": "JAVA_21",
  "client": ["ChatScreenMixin", "TitleScreenMixin"],
  "injectors": { "defaultRequire": 0 }
}
'''
