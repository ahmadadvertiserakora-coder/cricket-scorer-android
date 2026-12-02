CRICKET SCORER V11 ANDROID BUILD FIX

The uploaded GitHub Actions log showed:
- Buildozer cloned python-for-android from the master branch.
- Build then failed installing:
  charset_normalizer-3.5.3-cp314-cp314-android_24_arm64_v8a.whl
  with "not a supported wheel on this platform".

Fix:
- buildozer.spec now explicitly sets p4a.branch = develop.
- android.minapi remains 24.
- V11 Android No Ball strike-change correction is retained in main.py.

Replace these repository files:
1. main.py (repository root)
2. buildozer.spec (repository root)
3. .github/workflows/main.yml

IMPORTANT:
- Remove/replace the old workflow file under .github/workflows; do not place main.yml in repository root.
- Commit all three replacements.
- Open GitHub Actions and run "Build Cricket Scorer V11 APK".
- If successful, download the "Cricket-Scorer-V11-APK" artifact.

This ZIP is a source/build configuration package, not a compiled APK.
