#!/bin/bash
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=${OUT:-$PWD}
cd "$OUT"
A=${EXT:-$HOME/ext}/aosp9
FW=$A/fwbase/libs/androidfw
SC=$A/syscore
INC="-I$HERE/inc -I$FW/include -I$SC/libutils/include -I$SC/libcutils/include -I$SC/liblog/include -I$SC/base/include -I$SC/include -I$SC/libsystem/include"
FLAGS="-std=gnu++17 -O1 -g -w -fno-exceptions -DSTATIC_ANDROIDFW_FOR_TOOLS -D__ANDROID_API__=34 -D_GNU_SOURCE -include cstring"
SRCS="$FW/ResourceTypes.cpp $FW/LoadedArsc.cpp $FW/ChunkIterator.cpp $FW/TypeWrappers.cpp $FW/ResourceUtils.cpp $FW/Util.cpp $FW/LocaleData.cpp $FW/Idmap.cpp
 $SC/libutils/String8.cpp $SC/libutils/String16.cpp $SC/libutils/Unicode.cpp $SC/libutils/SharedBuffer.cpp $SC/libutils/VectorImpl.cpp $SC/libutils/Static.cpp
 $SC/base/stringprintf.cpp $SC/base/strings.cpp $SC/base/logging.cpp"
mkdir -p obj
OBJS=""
for s in $SRCS $HERE/rescheck.cpp $HERE/stubs.cpp; do
  o=obj/$(basename $s .cpp).o
  OBJS="$OBJS $o"
  if [ ! -f $o -o $s -nt $o ]; then clang++ $FLAGS $INC -c $s -o $o; fi
done
clang++ -o rescheck $OBJS -lpthread
