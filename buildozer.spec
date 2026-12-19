[app]
title = Expense Manager
package.name = expensemanager
package.domain = org.university
source.dir = .
source.include_exts = py,kv,ttf
source.exclude_dirs = .venv,venv,bin,.buildozer,.github
version = 0.1
requirements = python3,kivy,arabic_reshaper,python-bidi==0.4.2,future,six
orientation = portrait
fullscreen = 0
android.archs = arm64-v8a
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
