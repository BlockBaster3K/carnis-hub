#!/bin/bash
# Полный прогон проверки дерева мода компилятором на «шапочных» заглушках.
#   run_hdr.sh ДЕРЕВО_МОДА ИМЯ [быстрый]
# ДЕРЕВО_МОДА — каталог с src/main/java; ИМЯ — суффикс выходных файлов в /tmp/work.
# 1) шапочки из реальных исходников → 2) план (замыкание, заглушки, переименования) →
# 3) вывод дерева → 4) этап 1: classpath отдельно (+ автоправки по диагностике javac) → jar →
# 5) этап 2: мод против jar.
set -u
MOD="$1"; NAME="$2"; MODE="${3:-full}"
W=/tmp/work
cd "$W" || exit 2
IDX="--refs $W/hdr/refs.json --hdr $W/hdr/src --mod $MOD --sdk $W/sdk_classes.json --javalang $W/java_lang.json --jdksupers $W/sdk_supers.json --sdkmethods $W/sdk_methods.json --sdkstub java.util.UUID"
if [ "$MODE" = "full" ] || [ ! -d "$W/hdr/src" ]; then
  rm -rf "$W/hdr"
  mkdir -p "$W/hdr"
  python3 gen_headers.py "$W/hdr/src" $(cat layers.txt | tr "\n" " ") --allow-jdk /tmp/jdksrc2 --log "$W/hdr_parse_errors.tsv" --refs "$W/hdr/refs.json" || exit 3
fi
python3 hdr_tool.py plan $IDX --jre "$W/jre_cls" --jrenames "$W/jre_names.json" --out "$W/plan_$NAME.json" > "$W/plan_$NAME.log" 2>&1 || { tail -5 "$W/plan_$NAME.log"; exit 4; }
head -1 "$W/plan_$NAME.log"
rm -rf "$W/emit_$NAME"
python3 hdr_tool.py emit --plan "$W/plan_$NAME.json" $IDX --jre "$W/jre_cls" --jrenames "$W/jre_names.json" --out "$W/emit_$NAME" || exit 5
compile1() {
  rm -f "$W/stage1_$NAME.jar"
  node hdr_compile.js --files "$W/emit_$NAME/files_cp.txt" --out "$W/stage1_$NAME.json" --save-jar "$W/stage1_$NAME.jar" --label "cp:$NAME" > "$W/stage1_$NAME.log" 2>&1
}
compile1
for round in 1 2 3 4 5 6 7 8; do
  python3 fix_abstract.py --stage "$W/stage1_$NAME.json" --emit "$W/emit_$NAME" --plan "$W/plan_$NAME.json" \
      --out "$W/fix_${NAME}_$round.json" $IDX > "$W/fix_${NAME}_$round.log" 2>&1
  rc=$?
  if [ "$rc" != "1" ]; then
    [ "$rc" = "2" ] && tail -5 "$W/fix_${NAME}_$round.log"
    break
  fi
  echo "автоправки, раунд $round:"; head -8 "$W/fix_${NAME}_$round.log"
  compile1
done
head -45 "$W/stage1_$NAME.log"
if [ ! -s "$W/stage1_$NAME.jar" ]; then echo "jar этапа 1 не создан — этап 2 пропущен"; exit 6; fi
node hdr_compile.js --files "$W/emit_$NAME/files_mod.txt" --jar "$W/stage1_$NAME.jar" --out "$W/stage2_$NAME.json" --label "mod:$NAME" > "$W/stage2_$NAME.log" 2>&1
head -45 "$W/stage2_$NAME.log"
