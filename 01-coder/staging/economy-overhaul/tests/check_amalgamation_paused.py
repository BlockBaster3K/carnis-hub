from pathlib import Path
p=Path(__file__).resolve().parents[1]/'overlay/src/main/java/com/carnis/mod'
a=(p/'event/AmalgamationHandler.java').read_text()
assert '@Mod.EventBusSubscriber' not in a and '@SubscribeEvent' not in a
assert 'public static final double SEARCH_RADIUS = 12.0D;' in a
assert 'public static final int REQUIRED_MOBS = 4;' in a
assert 'ACTIVE' not in a and '.discard(' not in a and '.addFreshEntity(' not in a
for signature in ('onDamage(LivingHurtEvent event)', 'onHighBiomassPulse(ServerLevel level, BlockPos heartPos)',
                  'onLevelTick(TickEvent.LevelTickEvent event)', 'onLevelUnload(LevelEvent.Unload event)'):
    assert signature + ' { }' in a
assert 'AmalgamationHandler.onHighBiomassPulse(level, worldPosition)' in (p/'block/entity/PulsingHeartBlockEntity.java').read_text()
eye=(p/'economy/EyeEconomy.java').read_text()
assert 'HiveSpendJournal.Action.AMALGAM' in eye and 'data.prepareSpendDurably(plan)' in eye
basin=(p/'world/GastricBasins.java').read_text().split('private static void spawnAmalgam(',1)[1]
assert 'event=amalgam_deferred' in basin and 'addFreshEntity' not in basin
print('check_amalgamation_paused: PASS (source structure only)')
