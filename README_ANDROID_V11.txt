CRICKET SCORER V11 - ANDROID PROJECT

Included:
- main.py: Android/Kivy app with V11 no-ball correction
- buildozer.spec: Android packaging configuration
- .github/workflows/build.yml: GitHub Actions workflow

NO-BALL RULE
NO BALL asks for total runs INCLUDING the automatic 1-run no-ball extra.
1 total = 1 NB + 0 batter runs; no strike change.
2 total = 1 NB + 1 batter run; strike changes.
3 total = 1 NB + 2 batter runs; no strike change.
4 total = 1 NB + 3 batter runs; strike changes.
5 total = 1 NB + 4 batter runs; no strike change.
No-ball + bye and no-ball + leg-bye retain their existing separate behavior.

BUILD STEPS
1. Extract this ZIP into your GitHub repository root.
2. Keep the workflow at .github/workflows/build.yml.
3. Push/commit the files to GitHub.
4. Open GitHub Actions and run "Build Cricket Scorer V11 APK".
5. Download the "Cricket-Scorer-V11-APK" artifact from the completed workflow.

IMPORTANT: This is the corrected Android source/build project, not a compiled APK. An APK has not yet been built or tested here; the GitHub Actions build must succeed first.
