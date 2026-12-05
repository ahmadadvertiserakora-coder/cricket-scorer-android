[app]
title = Cricket Scorer
package.name = cricketscorer
package.domain = org.offlinecricketscorer
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,txt
version = 1.0.2
requirements = python3,kivy,charset-normalizer==3.4.9
orientation = portrait
fullscreen = 0
icon.filename = %(source.dir)s/cricket_logo.png
android.api = 35
android.minapi = 24
android.build_tools_version = 35.0.0
p4a.branch = develop
android.archs = arm64-v8a,armeabi-v7a
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
p4a.branch = develop
