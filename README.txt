CRICKET SCORER V11 - ANDROID BUILD FIX

What was fixed:
1. buildozer.spec: android.minapi changed from 23 to 24.
   The GitHub Actions log showed Python remote_debugging.c failing because
   preadv and pwritev were not declared for Android API 23.
2. Android No Ball logic:
   The entered total includes the automatic 1-run no-ball extra.
   Completed runs = total - 1; completed runs are credited to the batter.
   Strike changes when completed runs are odd.
   No-ball extra is recorded as exactly 1.
3. GitHub Actions workflow is included as main.yml.

HOW TO USE:
- Replace the repository's main.py with this package's main.py.
- Replace buildozer.spec with this package's buildozer.spec.
- Put main.yml at .github/workflows/main.yml (create folders if needed).
- Commit/push all three files.
- Open GitHub -> Actions -> Build Cricket Scorer V11 APK -> Run workflow.
- When successful, open the run and download the Cricket-Scorer-V11-APK artifact.

IMPORTANT:
This is a corrected source/build package, not a compiled APK.
The APK is only available after GitHub Actions completes successfully.
