#!/bin/sh
# Lightweight Gradle launcher. Uses the official wrapper when its JAR exists;
# otherwise downloads the pinned Gradle distribution and runs it directly.
set -eu
APP_HOME=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
GRADLE_VERSION=8.9
WRAPPER_JAR="$APP_HOME/gradle/wrapper/gradle-wrapper.jar"
if [ -f "$WRAPPER_JAR" ]; then
  if [ -n "${JAVA_HOME:-}" ]; then JAVACMD="$JAVA_HOME/bin/java"; else JAVACMD=java; fi
  exec "$JAVACMD" -classpath "$WRAPPER_JAR" org.gradle.wrapper.GradleWrapperMain "$@"
fi
if ! command -v java >/dev/null 2>&1; then echo "Java 17 atau lebih baru diperlukan." >&2; exit 1; fi
if command -v gradle >/dev/null 2>&1; then exec gradle "$@"; fi
CACHE_DIR="${GRADLE_USER_HOME:-$HOME/.gradle}/joko-distributions/gradle-$GRADLE_VERSION"
GRADLE_BIN="$CACHE_DIR/gradle-$GRADLE_VERSION/bin/gradle"
if [ ! -x "$GRADLE_BIN" ]; then
  mkdir -p "$CACHE_DIR"
  TMP_ZIP="$CACHE_DIR/gradle.zip"
  echo "Mengunduh Gradle $GRADLE_VERSION (pertama kali saja)..."
  if command -v curl >/dev/null 2>&1; then curl -fL "https://services.gradle.org/distributions/gradle-$GRADLE_VERSION-bin.zip" -o "$TMP_ZIP"
  elif command -v wget >/dev/null 2>&1; then wget -O "$TMP_ZIP" "https://services.gradle.org/distributions/gradle-$GRADLE_VERSION-bin.zip"
  else echo "curl atau wget diperlukan untuk mengunduh Gradle." >&2; exit 1; fi
  if ! command -v unzip >/dev/null 2>&1; then echo "unzip diperlukan untuk mengekstrak Gradle." >&2; exit 1; fi
  unzip -q -o "$TMP_ZIP" -d "$CACHE_DIR"
  rm -f "$TMP_ZIP"
fi
exec "$GRADLE_BIN" --project-dir "$APP_HOME" "$@"
