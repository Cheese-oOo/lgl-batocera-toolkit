#!/bin/bash
if [ -f /userdata/system/lgl_v45_patches/sinden_recoil.py ]; then
  exec python3 /userdata/system/lgl_v45_patches/sinden_recoil.py "$@"
elif [ -f /userdata/system/sinden_recoil/sinden_recoil.py ]; then
  exec python3 /userdata/system/sinden_recoil/sinden_recoil.py "$@"
fi
