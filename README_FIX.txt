CRICKET SCORER V11 ANDROID - JAVA 17 FIX

The latest uploaded GitHub Actions log shows the actual remaining failure:
Android Gradle plugin requires Java 17, but the runner was using Java 11
(/usr/lib/jvm/temurin-11-jdk-amd64).

This package fixes the workflow by adding actions/setup-java@v4 with
Temurin Java 17 before the Buildozer step. The workflow prints java -version
to verify the selected JDK.

It retains:
- p4a.branch = develop
- android.minapi = 24
- V11 No Ball: completed runs = total entered - 1; odd completed runs rotate strike;
  one no-ball extra is recorded.

Replace these in GitHub:
1. main.py in repository root
2. buildozer.spec in repository root
3. .github/workflows/main.yml

Commit changes, then Actions -> Build Cricket Scorer V11 APK -> Run workflow.
This is a source/build package, not a compiled APK.
