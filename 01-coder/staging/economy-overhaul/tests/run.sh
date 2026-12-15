#!/usr/bin/env bash
set -euo pipefail
HERE=$(cd "$(dirname "$0")/.." && pwd)
OUT=$(mktemp -d)
trap 'rm -rf "$OUT"' EXIT
mapfile -t SOURCES < <(find "$HERE/tests/stubs" "$HERE/overlay/src/main/java/com/carnis/mod/economy" -name '*.java' -print | sort)
SOURCES+=("$HERE/tests/StableCoverageSweepTest.java" "$HERE/tests/PromotionSatelliteSelectorTest.java" "$HERE/tests/HiveUpgradePresenceTest.java" "$HERE/tests/OrganSiteBackoffTest.java" "$HERE/tests/OrganGrowthBudgetTest.java" "$HERE/overlay/src/main/java/com/carnis/mod/event/ManualTendrilEvents.java" "$HERE/tests/ManualTendrilEventsTest.java" "$HERE/tests/ManualHiveBootstrapTest.java" "$HERE/tests/GrowthBoostPolicyTest.java" "$HERE/tests/NaturalSpawnSourceTest.java" "$HERE/tests/NaturalSeedAreaTest.java" "$HERE/overlay/src/main/java/com/carnis/mod/block/HiveMultipart.java" "$HERE/tests/HiveMultipartFenceTest.java" "$HERE/tests/PylonWorldFenceTest.java" "$HERE/tests/RibContactFenceTest.java" "$HERE/tests/AcceptedLegacyKillQueueTest.java" "$HERE/tests/LegacyKillSettlementTest.java" "$HERE/overlay/src/main/java/com/carnis/mod/event/AcceptedLegacyKillQueue.java" "$HERE/overlay/src/main/java/com/carnis/mod/event/LegacyKillSettlement.java" "$HERE/overlay/src/main/java/com/carnis/mod/ecology/RemainsEvents.java" "$HERE/tests/RemainsCreationSafetyTest.java" "$HERE/overlay/src/main/java/com/carnis/mod/event/HiveKillSettlement.java" "$HERE/overlay/src/main/java/com/carnis/mod/event/AmalgamationHandler.java" "$HERE/tests/AmalgamationDisabledTest.java" "$HERE/tests/HiveKillDurabilityTest.java" "$HERE/tests/PreyDurabilityTest.java" "$HERE/overlay/src/main/java/com/carnis/mod/fluid/TaintedSludgeFluid.java" "$HERE/overlay/src/main/java/com/carnis/mod/event/WaterInfectionEvents.java" "$HERE/overlay/src/main/java/com/carnis/mod/world/infection/FleshFeeding.java" "$HERE/tests/WaterInfectionEconomyTest.java" "$HERE/tests/FleshFeedingSafetyTest.java" "$HERE/tests/BoundFleshFeedingTest.java" "$HERE/overlay/src/main/java/com/carnis/mod/block/FleshIncineration.java" "$HERE/tests/DestructionFenceTest.java" "$HERE/overlay/src/main/java/com/carnis/mod/world/DigestionSettlement.java" "$HERE/overlay/src/main/java/com/carnis/mod/world/BloodflowTransfer.java" "$HERE/overlay/src/main/java/com/carnis/mod/world/SkystalkerBirths.java" "$HERE/overlay/src/main/java/com/carnis/mod/world/LegacyFeedingSettlement.java" "$HERE/overlay/src/main/java/com/carnis/mod/world/HiveRemainsSettlement.java" "$HERE/overlay/src/main/java/com/carnis/mod/world/MaggotItemMeal.java" "$HERE/tests/MaggotItemMealTest.java" "$HERE/overlay/src/main/java/com/carnis/mod/ecology/MaggotForaging.java" "$HERE/tests/fixtures/com/carnis/mod/capability/biomass/PlayerBiomassData.java" "$HERE/tests/TreasuryLedgerTest.java" "$HERE/tests/HiveTreasuryDataTest.java" "$HERE/tests/HiveOwnershipTest.java" "$HERE/tests/HiveOwnershipDataTest.java" "$HERE/tests/TreasuryInvariantTest.java" "$HERE/tests/HiveEconomyDataTest.java" "$HERE/tests/HiveEconomyStoreTest.java" "$HERE/tests/LegacyFundEscrowTest.java" "$HERE/tests/HiveEconomyBootstrapTest.java" "$HERE/tests/PreyRegistryTest.java" "$HERE/tests/DigestionSettlementTest.java" "$HERE/tests/DigestionIdentityTest.java" "$HERE/tests/PhysicalOrganLifecycleTest.java" "$HERE/tests/FluidBasinAnchorTest.java" "$HERE/tests/BasinAnchorIdentityTest.java" "$HERE/tests/BasinAssemblyProgressTest.java" "$HERE/tests/BasinFleshOwnershipTest.java" "$HERE/tests/BasinBuildEconomyTest.java" "$HERE/tests/WindowsEconomyStoreTest.java" "$HERE/tests/com/carnis/mod/economy/DirectorySyncTest.java" "$HERE/tests/EyeEconomyTest.java" "$HERE/tests/EyeReinforcementSafetyTest.java" "$HERE/tests/HeartOrganSupportTest.java" "$HERE/tests/HeartOrganEconomyTest.java" "$HERE/tests/LegacyHeartSiteFenceTest.java" "$HERE/tests/HeartSentinelBirthTest.java" "$HERE/tests/HeartBirthEconomyTest.java" "$HERE/tests/BasinBirthEconomyTest.java" "$HERE/tests/BulbBirthEconomyTest.java" "$HERE/tests/BulbConstructionEconomyTest.java" "$HERE/tests/BulbGrowthEconomyTest.java" "$HERE/tests/PillarEconomyTest.java" "$HERE/tests/DomeClaimsTest.java" "$HERE/tests/DomeEconomyTest.java" "$HERE/tests/FleshSupportEconomyTest.java" "$HERE/tests/SpireEconomyTest.java" "$HERE/tests/WhipEconomyTest.java" "$HERE/tests/BloomerEconomyTest.java" "$HERE/tests/SynapticPylonEconomyTest.java" "$HERE/tests/RibBufferSupportTest.java" "$HERE/tests/RibFleshSupportTest.java" "$HERE/tests/RibEconomyTest.java" "$HERE/tests/HiveNodeIdentityTest.java" "$HERE/tests/HiveGameBindingsTest.java" "$HERE/tests/HivePromotionJournalTest.java" "$HERE/tests/PromotionEvidenceTest.java" "$HERE/tests/PromotionDurabilityTest.java" "$HERE/tests/BloodflowTransferTest.java" "$HERE/tests/BloodflowSafetyTest.java" "$HERE/tests/FreeGrowthJournalTest.java" "$HERE/tests/HiveSpendJournalTest.java" "$HERE/tests/HiveSpendInvariantTest.java" "$HERE/tests/SpendSchedulingTest.java" "$HERE/tests/HiveGameDiagnosticsTest.java" "$HERE/tests/PostReplaceFailureTest.java" "$HERE/tests/HiveStarterJournalTest.java" "$HERE/tests/HivePromotionObserverTest.java" "$HERE/tests/SkystalkerBirthsTest.java" "$HERE/tests/LegacyFeedingSettlementTest.java" "$HERE/tests/HiveMemberBindingsTest.java" "$HERE/tests/PreyClassifierTest.java" "$HERE/tests/HiveHeartExperimentTest.java" "$HERE/tests/HiveFocusGameTest.java" "$HERE/tests/TendrilInoculationTest.java" "$HERE/tests/HiveRemainsSettlementTest.java" "$HERE/tests/HiveRemainsSafetyTest.java" "$HERE/tests/SeedFleshEconomyTest.java" "$HERE/tests/SeedBufferEconomyTest.java" "$HERE/tests/NexusGroundPolicyTest.java" "$HERE/tests/VegetationBudgetTest.java" "$HERE/tests/VeinGrowthEconomyTest.java" "$HERE/tests/AbsorbBufferEconomyTest.java" "$HERE/tests/ReinfectBufferEconomyTest.java" "$HERE/tests/FloraGrowthFenceTest.java" "$HERE/tests/HiveAlarmEconomyTest.java" "$HERE/tests/OrganAlarmEconomyTest.java" "$HERE/tests/com/carnis/mod/economy/BoundedInputStreamTest.java")
SOURCES+=("$HERE/overlay/src/main/java/com/carnis/mod/world/infection/VeinGeometryPolicy.java" "$HERE/tests/VeinGeometryPolicyTest.java")
if [[ -n "${ECJ_JAR:-}" ]]; then
  "${JAVA:-java}" -jar "$ECJ_JAR" -17 -d "$OUT" "${SOURCES[@]}"
elif [[ "${CARNIS_WINDOWS_SMOKE:-0}" == "1" ]]; then
  # Windows CreateProcess has a command-length limit; javac reads a native-path argfile.
  for source in "${SOURCES[@]}"; do printf '"%s"\n' "$(cygpath -m "$source")"; done > "$OUT/sources.txt"
  "${JAVAC:-javac}" --release 17 -encoding UTF-8 -d "$(cygpath -m "$OUT")" "@$(cygpath -m "$OUT/sources.txt")"
else
  "${JAVAC:-javac}" --release 17 -d "$OUT" "${SOURCES[@]}"
fi
if [[ "${CARNIS_WINDOWS_SMOKE:-0}" == "1" ]]; then
  CLASSES=$(cygpath -m "$OUT")
  "${JAVA:-java}" -cp "$CLASSES" com.carnis.mod.economy.DirectorySyncTest
  "${JAVA:-java}" -cp "$CLASSES" HiveEconomyStoreTest
  "${JAVA:-java}" -cp "$CLASSES" HiveEconomyBootstrapTest
  "${JAVA:-java}" -cp "$CLASSES" WindowsEconomyStoreTest
  exit 0
fi
"${JAVA:-java}" -cp "$OUT" com.carnis.mod.economy.DirectorySyncTest
"${JAVA:-java}" -cp "$OUT" StableCoverageSweepTest
"${JAVA:-java}" -cp "$OUT" PromotionSatelliteSelectorTest
"${JAVA:-java}" -cp "$OUT" HiveUpgradePresenceTest
"${JAVA:-java}" -cp "$OUT" OrganSiteBackoffTest
"${JAVA:-java}" -cp "$OUT" OrganGrowthBudgetTest
"${JAVA:-java}" -cp "$OUT" ManualTendrilEventsTest
"${JAVA:-java}" -cp "$OUT" ManualHiveBootstrapTest
"${JAVA:-java}" -cp "$OUT" GrowthBoostPolicyTest
"${JAVA:-java}" -cp "$OUT" VeinGeometryPolicyTest
"${JAVA:-java}" -cp "$OUT" TreasuryLedgerTest
"${JAVA:-java}" -cp "$OUT" HiveTreasuryDataTest

"${JAVA:-java}" -cp "$OUT" HiveOwnershipTest
"${JAVA:-java}" -cp "$OUT" HiveOwnershipDataTest
"${JAVA:-java}" -cp "$OUT" TreasuryInvariantTest
"${JAVA:-java}" -cp "$OUT" HiveEconomyDataTest
"${JAVA:-java}" -cp "$OUT" HiveEconomyStoreTest
"${JAVA:-java}" -cp "$OUT" LegacyFundEscrowTest
"${JAVA:-java}" -cp "$OUT" HiveEconomyBootstrapTest
"${JAVA:-java}" -cp "$OUT" PreyRegistryTest
"${JAVA:-java}" -cp "$OUT" DigestionSettlementTest
"${JAVA:-java}" -cp "$OUT" DigestionIdentityTest
"${JAVA:-java}" -cp "$OUT" PhysicalOrganLifecycleTest
"${JAVA:-java}" -cp "$OUT" FluidBasinAnchorTest
"${JAVA:-java}" -cp "$OUT" BasinAnchorIdentityTest
"${JAVA:-java}" -cp "$OUT" BasinAssemblyProgressTest
"${JAVA:-java}" -cp "$OUT" BasinFleshOwnershipTest
"${JAVA:-java}" -cp "$OUT" BasinBuildEconomyTest
"${JAVA:-java}" -cp "$OUT" EyeEconomyTest
"${JAVA:-java}" -cp "$OUT" EyeReinforcementSafetyTest
"${JAVA:-java}" -cp "$OUT" HeartOrganSupportTest
"${JAVA:-java}" -cp "$OUT" HeartOrganEconomyTest
"${JAVA:-java}" -cp "$OUT" LegacyHeartSiteFenceTest
"${JAVA:-java}" -cp "$OUT" HeartSentinelBirthTest
"${JAVA:-java}" -cp "$OUT" HeartBirthEconomyTest
"${JAVA:-java}" -cp "$OUT" BasinBirthEconomyTest
"${JAVA:-java}" -cp "$OUT" BulbBirthEconomyTest
"${JAVA:-java}" -cp "$OUT" BulbConstructionEconomyTest
"${JAVA:-java}" -cp "$OUT" BulbGrowthEconomyTest
"${JAVA:-java}" -cp "$OUT" PillarEconomyTest
"${JAVA:-java}" -cp "$OUT" DomeClaimsTest
"${JAVA:-java}" -cp "$OUT" DomeEconomyTest
"${JAVA:-java}" -cp "$OUT" FleshSupportEconomyTest
"${JAVA:-java}" -cp "$OUT" SpireEconomyTest
"${JAVA:-java}" -cp "$OUT" WhipEconomyTest
"${JAVA:-java}" -cp "$OUT" BloomerEconomyTest
"${JAVA:-java}" -cp "$OUT" SynapticPylonEconomyTest
"${JAVA:-java}" -cp "$OUT" RibBufferSupportTest
"${JAVA:-java}" -cp "$OUT" RibFleshSupportTest
"${JAVA:-java}" -cp "$OUT" RibEconomyTest
python3 "$HERE/tests/check_spire_overlay.py"
python3 "$HERE/tests/check_whip_overlay.py"
python3 "$HERE/tests/check_bloomer_overlay.py"
python3 "$HERE/tests/check_synaptic_pylon_overlay.py"
python3 "$HERE/tests/check_rib_overlay.py"
python3 "$HERE/tests/check_dome_overlay.py"
python3 "$HERE/tests/check_pillar_overlay.py"
python3 "$HERE/tests/check_eye_overlay.py"
python3 "$HERE/tests/check_pool_overlay.py"
python3 "$HERE/tests/check_basin_build_overlay.py"
"${JAVA:-java}" -cp "$OUT" HiveNodeIdentityTest
"${JAVA:-java}" -cp "$OUT" HiveGameBindingsTest
python3 "$HERE/tests/check_identity_overlay.py"
"${JAVA:-java}" -cp "$OUT" HivePromotionJournalTest
"${JAVA:-java}" -cp "$OUT" PromotionEvidenceTest
"${JAVA:-java}" -cp "$OUT" PromotionDurabilityTest
python3 "$HERE/tests/check_hud_overlay.py" ${CARNIS_BASE_DIR:+"$CARNIS_BASE_DIR"}
"${JAVA:-java}" -cp "$OUT" com.carnis.mod.economy.BoundedInputStreamTest
"${JAVA:-java}" -cp "$OUT" BloodflowTransferTest
"${JAVA:-java}" -cp "$OUT" BloodflowSafetyTest
"${JAVA:-java}" -cp "$OUT" FreeGrowthJournalTest
"${JAVA:-java}" -cp "$OUT" HiveSpendJournalTest
python3 "$HERE/tests/check_bloodflow_overlay.py"
"${JAVA:-java}" -cp "$OUT" HiveSpendInvariantTest
"${JAVA:-java}" -cp "$OUT" SpendSchedulingTest
"${JAVA:-java}" -cp "$OUT" HiveGameDiagnosticsTest
"${JAVA:-java}" -Djava.security.manager=allow -cp "$OUT" PostReplaceFailureTest
python3 "$HERE/tests/check_economy_commands.py"
"${JAVA:-java}" -cp "$OUT" HiveStarterJournalTest
"${JAVA:-java}" -cp "$OUT" HivePromotionObserverTest
python3 "$HERE/tests/check_skystalker_cap.py"
"${JAVA:-java}" -cp "$OUT" SkystalkerBirthsTest
"${JAVA:-java}" -cp "$OUT" LegacyFeedingSettlementTest
python3 "$HERE/tests/check_feeding_overlay.py"
python3 "$HERE/tests/check_chunk_death_overlay.py"
"${JAVA:-java}" -cp "$OUT" HiveMemberBindingsTest
"${JAVA:-java}" -cp "$OUT" PreyClassifierTest
"${JAVA:-java}" -cp "$OUT" HiveHeartExperimentTest
"${JAVA:-java}" -cp "$OUT" NaturalSpawnSourceTest
"${JAVA:-java}" -cp "$OUT" NaturalSeedAreaTest
"${JAVA:-java}" -cp "$OUT" HiveFocusGameTest
"${JAVA:-java}" -cp "$OUT" TendrilInoculationTest
"${JAVA:-java}" -cp "$OUT" HiveRemainsSettlementTest
"${JAVA:-java}" -cp "$OUT" HiveRemainsSafetyTest
"${JAVA:-java}" -cp "$OUT" RemainsCreationSafetyTest
"${JAVA:-java}" -cp "$OUT" HiveKillDurabilityTest
"${JAVA:-java}" -cp "$OUT" AmalgamationDisabledTest
python3 "$HERE/tests/check_amalgamation_paused.py"
"${JAVA:-java}" -cp "$OUT" PreyDurabilityTest
"${JAVA:-java}" -cp "$OUT" SeedFleshEconomyTest
"${JAVA:-java}" -cp "$OUT" SeedBufferEconomyTest
"${JAVA:-java}" -cp "$OUT" NexusGroundPolicyTest
"${JAVA:-java}" -cp "$OUT" VegetationBudgetTest
"${JAVA:-java}" -cp "$OUT" VeinGrowthEconomyTest
"${JAVA:-java}" -cp "$OUT" AbsorbBufferEconomyTest
"${JAVA:-java}" -cp "$OUT" ReinfectBufferEconomyTest
"${JAVA:-java}" -cp "$OUT" FloraGrowthFenceTest
"${JAVA:-java}" -cp "$OUT" AcceptedLegacyKillQueueTest
"${JAVA:-java}" -cp "$OUT" LegacyKillSettlementTest
python3 "$HERE/tests/check_legacy_kill_overlay.py"
"${JAVA:-java}" -cp "$OUT" RibContactFenceTest
"${JAVA:-java}" -cp "$OUT" PylonWorldFenceTest
"${JAVA:-java}" -cp "$OUT" HiveMultipartFenceTest
"${JAVA:-java}" -cp "$OUT" DestructionFenceTest
"${JAVA:-java}" -cp "$OUT" WaterInfectionEconomyTest
"${JAVA:-java}" -cp "$OUT" FleshFeedingSafetyTest
"${JAVA:-java}" -cp "$OUT" BoundFleshFeedingTest
"${JAVA:-java}" -cp "$OUT" MaggotItemMealTest
python3 "$HERE/tests/check_maggot_meal_overlay.py"
python3 "$HERE/tests/check_flesh_feeding_overlay.py"
python3 "$HERE/tests/check_water_infection_overlay.py"
python3 "$HERE/tests/check_destruction_overlay.py"
python3 "$HERE/tests/check_multipart_fence.py"
"${JAVA:-java}" -cp "$OUT" HiveAlarmEconomyTest
"${JAVA:-java}" -cp "$OUT" OrganAlarmEconomyTest
python3 "$HERE/tests/check_prey_tags.py"

python3 "$HERE/tests/check_new_game_paths.py"
python3 "$HERE/tests/check_natural_spawn_overlay.py"
python3 "$HERE/tests/check_seed_overlay.py"
python3 "$HERE/tests/check_vein_overlay.py"
python3 "$HERE/tests/check_absorb_overlay.py"
python3 "$HERE/tests/check_reinfect_overlay.py"
python3 "$HERE/tests/check_flora_fence.py"
python3 "$HERE/tests/check_relay_alarm_overlay.py"
# Isolated world-mutation helper test uses its own minimal game stubs.
WORLD_OUT=$(mktemp -d)
trap 'rm -rf "$OUT" "$WORLD_OUT"' EXIT
mapfile -t WORLD_SOURCES < <(find "$HERE/tests/world-stubs" -name '*.java' -print | sort)
WORLD_SOURCES+=("$HERE/overlay/src/main/java/com/carnis/mod/world/PromotionWorldChanges.java" "$HERE/tests/PromotionWorldChangesTest.java")
if [[ -n "${ECJ_JAR:-}" ]]; then
  "${JAVA:-java}" -jar "$ECJ_JAR" -17 -d "$WORLD_OUT" "${WORLD_SOURCES[@]}"
else
  "${JAVAC:-javac}" --release 17 -d "$WORLD_OUT" "${WORLD_SOURCES[@]}"
fi
"${JAVA:-java}" -cp "$WORLD_OUT" PromotionWorldChangesTest
# Exercise the feast loop separately; the settlement itself is tested with its real implementation above.
FEAST_OUT=$(mktemp -d)
trap 'rm -rf "$OUT" "$WORLD_OUT" "$FEAST_OUT"' EXIT
mapfile -t FEAST_SOURCES < <(find "$HERE/tests/feast-stubs" -name '*.java' -print | sort)
FEAST_SOURCES+=("$HERE/overlay/src/main/java/com/carnis/mod/entity/ai/AmalgamBiomassFeast.java" "$HERE/tests/AmalgamBiomassFeastTest.java")
if [[ -n "${ECJ_JAR:-}" ]]; then
  "${JAVA:-java}" -jar "$ECJ_JAR" -17 -d "$FEAST_OUT" "${FEAST_SOURCES[@]}"
else
  "${JAVAC:-javac}" --release 17 -d "$FEAST_OUT" "${FEAST_SOURCES[@]}"
fi
"${JAVA:-java}" -cp "$FEAST_OUT" AmalgamBiomassFeastTest
SEED_BE_OUT=$(mktemp -d)
trap 'rm -rf "$OUT" "$WORLD_OUT" "$FEAST_OUT" "$SEED_BE_OUT"' EXIT
mapfile -t SEED_BE_SOURCES < <(find "$HERE/tests/seed-be-stubs" -name '*.java' -print | sort)
SEED_BE_SOURCES+=("$HERE/tests/stubs/net/minecraft/nbt/Tag.java" "$HERE/tests/stubs/net/minecraft/nbt/ListTag.java" "$HERE/tests/stubs/net/minecraft/nbt/CompoundTag.java" "$HERE/overlay/src/main/java/com/carnis/mod/economy/HiveNodeIdentity.java" "$HERE/overlay/src/main/java/com/carnis/mod/block/entity/FleshTransitionBlockEntity.java" "$HERE/overlay/src/main/java/com/carnis/mod/block/entity/FleshVeinsBlockEntity.java" "$HERE/overlay/src/main/java/com/carnis/mod/block/entity/HiveStructureBlockEntity.java" "$HERE/tests/SeedFleshBlockEntityTest.java" "$HERE/tests/VeinBlockEntityTest.java" "$HERE/tests/BufferBlockEntityTest.java")
if [[ -n "${ECJ_JAR:-}" ]]; then
  "${JAVA:-java}" -jar "$ECJ_JAR" -17 -d "$SEED_BE_OUT" "${SEED_BE_SOURCES[@]}"
else
  "${JAVAC:-javac}" --release 17 -d "$SEED_BE_OUT" "${SEED_BE_SOURCES[@]}"
fi
"${JAVA:-java}" -cp "$SEED_BE_OUT" SeedFleshBlockEntityTest
"${JAVA:-java}" -cp "$SEED_BE_OUT" VeinBlockEntityTest
"${JAVA:-java}" -cp "$SEED_BE_OUT" BufferBlockEntityTest
# Exercise actual item classifier and disabled random-tick loop without game dependencies.
FORAGE_OUT=$(mktemp -d)
trap 'rm -rf "$OUT" "$WORLD_OUT" "$FEAST_OUT" "$SEED_BE_OUT" "$FORAGE_OUT"' EXIT
mapfile -t FORAGE_SOURCES < <(find "$HERE/tests/foraging-stubs" -name '*.java' -print | sort)
FORAGE_SOURCES+=("$HERE/overlay/src/main/java/com/carnis/mod/ecology/MaggotForaging.java" "$HERE/tests/MaggotForagingTest.java")
if [[ -n "${ECJ_JAR:-}" ]]; then
  "${JAVA:-java}" -jar "$ECJ_JAR" -17 -d "$FORAGE_OUT" "${FORAGE_SOURCES[@]}"
else
  "${JAVAC:-javac}" --release 17 -d "$FORAGE_OUT" "${FORAGE_SOURCES[@]}"
fi
"${JAVA:-java}" -cp "$FORAGE_OUT" MaggotForagingTest
# Exercise real relay block entity anchor serialization, without Geckolib or Forge.
RELAY_OUT=$(mktemp -d)
trap 'rm -rf "$OUT" "$WORLD_OUT" "$FEAST_OUT" "$SEED_BE_OUT" "$FORAGE_OUT" "$RELAY_OUT"' EXIT
mapfile -t RELAY_SOURCES < <(find "$HERE/tests/relay-be-stubs" -name '*.java' -print | sort)
RELAY_SOURCES+=("$HERE/tests/stubs/net/minecraft/core/BlockPos.java" "$HERE/tests/stubs/net/minecraft/core/Direction.java" "$HERE/tests/stubs/net/minecraft/nbt/Tag.java" "$HERE/tests/stubs/net/minecraft/nbt/ListTag.java" "$HERE/tests/stubs/net/minecraft/nbt/CompoundTag.java" "$HERE/overlay/src/main/java/com/carnis/mod/block/entity/EyeRelayBlockEntity.java" "$HERE/tests/RelayBlockEntityTest.java")
if [[ -n "${ECJ_JAR:-}" ]]; then
  "${JAVA:-java}" -jar "$ECJ_JAR" -17 -d "$RELAY_OUT" "${RELAY_SOURCES[@]}"
else
  "${JAVAC:-javac}" --release 17 -d "$RELAY_OUT" "${RELAY_SOURCES[@]}"
fi
"${JAVA:-java}" -cp "$RELAY_OUT" RelayBlockEntityTest
# Compile and exercise actual alarm event with a simulated network and Forge events.
ALARM_OUT=$(mktemp -d)
trap 'rm -rf "$OUT" "$WORLD_OUT" "$FEAST_OUT" "$SEED_BE_OUT" "$FORAGE_OUT" "$RELAY_OUT" "$ALARM_OUT"' EXIT
mapfile -t ALARM_SOURCES < <(find "$HERE/tests/alarm-stubs" -name '*.java' -print | sort)
ALARM_SOURCES+=("$HERE/overlay/src/main/java/com/carnis/mod/event/HiveRelayAlarm.java" "$HERE/tests/RelayAlarmRoutingTest.java")
if [[ -n "${ECJ_JAR:-}" ]]; then
  "${JAVA:-java}" -jar "$ECJ_JAR" -17 -d "$ALARM_OUT" "${ALARM_SOURCES[@]}"
else
  "${JAVAC:-javac}" --release 17 -d "$ALARM_OUT" "${ALARM_SOURCES[@]}"
fi
"${JAVA:-java}" -cp "$ALARM_OUT" RelayAlarmRoutingTest

python3 "$HERE/tests/check_flesh_support_overlay.py"

python3 "$HERE/tests/check_growth_boost.py"
# Exercise the real feeding goal with a deterministic mocked world and settlement.
FEEDING_OUT=$(mktemp -d)
trap 'rm -rf "$OUT" "$WORLD_OUT" "$FEAST_OUT" "$SEED_BE_OUT" "$FORAGE_OUT" "$RELAY_OUT" "$ALARM_OUT" "$FEEDING_OUT"' EXIT
mapfile -t FEEDING_SOURCES < <(find "$HERE/tests/feeding-goal-stubs" -name '*.java' -print | sort)
FEEDING_SOURCES+=("$HERE/overlay/src/main/java/com/carnis/mod/entity/ai/CarnisFeedingGoal.java" "$HERE/tests/FeedingGoalBehaviorTest.java")
if [[ -n "${ECJ_JAR:-}" ]]; then
  "${JAVA:-java}" -jar "$ECJ_JAR" -17 -d "$FEEDING_OUT" "${FEEDING_SOURCES[@]}"
else
  "${JAVAC:-javac}" --release 17 -d "$FEEDING_OUT" "${FEEDING_SOURCES[@]}"
fi
"${JAVA:-java}" -cp "$FEEDING_OUT" FeedingGoalBehaviorTest
python3 "$HERE/tests/check_infected_feeding.py" ${CARNIS_BASE_DIR:+"$CARNIS_BASE_DIR"}
python3 "$HERE/tests/check_test9_integration.py"
if [[ -n "${CARNIS_BASE_DIR:-}" ]]; then
  bash "$HERE/tests/run-engine-test.sh"
fi
