[app]
title = Cricket Scorer
package.name = cricketscorer
package.domain = org.offlinecricketscorer
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,txt
icon.filename = %(source.dir)s/cricket_logo.png
version = 1.0.1
requirements = python3,kivy
orientation = portrait
fullscreen = 0
android.api = 35
android.minapi = 24
android.archs = arm64-v8a,armeabi-v7a
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
