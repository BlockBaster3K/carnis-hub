#!/usr/bin/env bash
set -euo pipefail
HERE=$(cd "$(dirname "$0")/.." && pwd)
: "${CARNIS_BASE_DIR:?Set CARNIS_BASE_DIR to the extracted 4.11.0 base}"
OUT=$(mktemp -d)
trap 'rm -rf "$OUT"' EXIT
mkdir -p "$OUT/stubs" "$OUT/classes"
cp -R "$HERE/tests/stubs/." "$OUT/stubs/"
cp -R "$HERE/tests/engine-stubs/." "$OUT/stubs/"
rm "$OUT/stubs/com/carnis/mod/world/infection/VeinMutationEngine.java" "$OUT/stubs/com/carnis/mod/world/infection/VeinTierEngine.java"
mapfile -t SOURCES < <(find "$OUT/stubs" "$HERE/overlay/src/main/java/com/carnis/mod/economy" -name '*.java' -print | sort)
SOURCES+=("$HERE/overlay/src/main/java/com/carnis/mod/world/infection/HeartBirthInfection.java" "$HERE/tests/HeartBirthInfectionTest.java" "$HERE/overlay/src/main/java/com/carnis/mod/world/infection/VeinPendingPulses.java" "$HERE/overlay/src/main/java/com/carnis/mod/world/infection/VeinMutationEngine.java" "$HERE/overlay/src/main/java/com/carnis/mod/world/infection/VeinTierEngine.java" "$HERE/overlay/src/main/java/com/carnis/mod/world/infection/VeinGeometryWorld.java" "$HERE/overlay/src/main/java/com/carnis/mod/world/infection/VeinGeometryPolicy.java" "$HERE/overlay/src/main/java/com/carnis/mod/world/infection/FleshFeeding.java" "$HERE/overlay/src/main/java/com/carnis/mod/block/FleshIncineration.java" "$HERE/overlay/src/main/java/com/carnis/mod/block/HiveMultipart.java" "$HERE/overlay/src/main/java/com/carnis/mod/world/BloodflowTransfer.java" "$HERE/tests/fixtures/com/carnis/mod/capability/biomass/PlayerBiomassData.java" "$HERE/tests/EngineIntegrationTest.java" "$HERE/tests/HeartTargetPriorityTest.java" "$HERE/tests/GrowthRadiusEngineTest.java" "$HERE/tests/com/carnis/mod/world/infection/VeinGeometryWorldTest.java")
if [[ -n "${ECJ_JAR:-}" ]]; then
  "${JAVA:-java}" -jar "$ECJ_JAR" -17 -d "$OUT/classes" "${SOURCES[@]}"
else
  "${JAVAC:-javac}" --release 17 -d "$OUT/classes" "${SOURCES[@]}"
fi
"${JAVA:-java}" -cp "$OUT/classes" HeartBirthInfectionTest
"${JAVA:-java}" -cp "$OUT/classes" EngineIntegrationTest
"${JAVA:-java}" -cp "$OUT/classes" HeartTargetPriorityTest
"${JAVA:-java}" -cp "$OUT/classes" GrowthRadiusEngineTest
"${JAVA:-java}" -cp "$OUT/classes" com.carnis.mod.world.infection.VeinGeometryWorldTest
