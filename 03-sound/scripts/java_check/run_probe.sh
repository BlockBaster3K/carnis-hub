#!/bin/bash
# Контрольный прогон: дерево мода + заведомо сломанный ZzzProbe.java против jar этапа 1.
#   run_probe.sh ДЕРЕВО_МОДА ИМЯ  (plan_ИМЯ.json и stage1_ИМЯ.jar должны существовать)
set -u
MOD="$1"; NAME="$2"
W=/tmp/work
cd "$W" || exit 2
IDX="--refs $W/hdr/refs.json --hdr $W/hdr/src --mod $MOD --sdk $W/sdk_classes.json --javalang $W/java_lang.json --jdksupers $W/sdk_supers.json --sdkmethods $W/sdk_methods.json --sdkstub java.util.UUID"
rm -rf "$W/emit_probe_$NAME"
python3 hdr_tool.py emit --plan "$W/plan_tree.json" $IDX --jre "$W/jre_cls" --jrenames "$W/jre_names.json" --out "$W/emit_probe_$NAME" || exit 5
node hdr_compile.js --files "$W/emit_probe_$NAME/files_mod.txt" --jar "$W/stage1_$NAME.jar" --out "$W/stage2_probe_$NAME.json" --label "probe:$NAME" > "$W/stage2_probe_$NAME.log" 2>&1
head -20 "$W/stage2_probe_$NAME.log"
