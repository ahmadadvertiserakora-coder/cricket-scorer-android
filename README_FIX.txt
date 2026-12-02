LATEST ANDROID BUILD FIX - BRANCH VERIFICATION

The newest uploaded run still failed with:
charset_normalizer-3.5.3-cp314-cp314-android_24_arm64_v8a.whl is not a supported wheel.

The run log confirms Java 17 is now active. However, it also confirms Buildozer ran:
git clone -b master ... kivy/python-for-android.git
So the p4a develop setting had NOT reached the Buildozer config used in that run.

This package fixes that and makes GitHub verify it before the lengthy build:
- buildozer.spec has `p4a.branch = develop` inside [app].
- workflow prints and checks that exact setting before running Buildozer.
- Java 17 remains configured.
- min API is 24 and architecture is arm64-v8a only.
- main.py includes the V11 plain No Ball strike rotation fix.

IMPORTANT: Replace all three files at exactly these paths:
1. main.py
2. buildozer.spec
3. .github/workflows/main.yml

Do not upload buildozer.spec under another name or in a subfolder.
Do not use the root-level main.yml.
After commit, run Actions. The new log must show:
p4a.branch = develop
and `git clone -b develop ... python-for-android`.
If it shows master, stop and send the screenshot; do not wait 15 minutes.

This is a source package, not a compiled APK.
