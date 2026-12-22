#!/bin/sh
# ./build.sh /path/to/lvgl   (LVGL v9.5.0)
set -e
cd "$(dirname "$0")"
L=${1:-lvgl}; mkdir -p build
find "$L/src" -name '*.c' | xargs -P 4 -I{} sh -c 'o=build/$(echo "{}" | tr "/" "_").o; [ -f "$o" ] || gcc -O1 -w -DLV_CONF_INCLUDE_SIMPLE -I. -I"'"$L"'" -c "{}" -o "$o"'
gcc -O1 -Wall -Wextra -fsanitize=address,undefined -DLV_CONF_INCLUDE_SIMPLE -DLV_LVGL_H_INCLUDE_SIMPLE -I. -I"$L" sim_main.c ../main/ui.c build/*.o -lm -lpthread -o survibe_sim
./survibe_sim
