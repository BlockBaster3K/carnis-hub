#!/usr/bin/env python3
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'overlay/src/main/java/com/carnis/mod'
alarm=(p/'event/HiveRelayAlarm.java').read_text()
eye=(p/'economy/EyeEconomy.java').read_text()
network=(p/'world/EyeRelayNetwork.java').read_text()
relay=(p/'block/entity/EyeRelayBlockEntity.java').read_text()
assert 'nearestHeart' not in alarm and 'resolveNexus' not in alarm
for x in ('CarnisWorldData', 'tryConsumeBiomassPoints', 'addBiomassPoints', 'level.addFreshEntity'):
    assert x not in alarm, x
for x in ('HiveAlarmEconomy.heart', 'HiveAlarmEconomy.nexus', 'HiveAlarmEconomy.member(level, guard)',
          'hive.equals(HiveAlarmEconomy.member(level, m))', 'HiveAlarmEconomy.eyeMatches',
          'EyeEconomy.reinforce(level, eye, mob, action, hive, instance, sourceValid)', 'net.enabled(level, eye, slot, base, token)',
          'binding.instance().equals(relay.economicEyeInstance())', 'EyeRelayBlock.isComplete(level, base)'):
    assert x in alarm, x
assert 'REINFORCEMENT_LIGHT' in alarm and 'REINFORCEMENT_HEAVY' in alarm
assert alarm.index('mob.finalizeSpawn') < alarm.index('HiveAlarmEconomy.eyeMatches(level, eye, hive, instance)) continue') < alarm.index('EyeEconomy.reinforce(level, eye, mob')
assert 'catch (RuntimeException failure)' in alarm and 'throttle.used(level, eye); return;' in alarm
assert 'originalEye.equals(economicEye)' in network and network.index('var originalEye =') < network.index('level.setBlockAndUpdate(site,') < network.index('var economicEye =') < network.index('relay.bind(pos, i, token,')
assert 'tag.putUUID("EconomyEyeInstance", economicEyeInstance)' in relay and 'tag.hasUUID("EconomyEyeInstance")' in relay
assert 'HiveAlarmEconomy.organSource(level, pos)' in alarm and 'HiveAlarmEconomy.organMatches(level, pos, organ)' in alarm
assert 'sourceValid.getAsBoolean()' in alarm and 'valid.getAsBoolean() && EyeRelayNetwork.get(level).linkedTo' in alarm
assert 'afterPrepare == null || !eye.equals(afterPrepare) || !sourceStillValid' in eye
assert '!sourceStillValid || !eye.equals(afterBind)' in eye
assert 'STARTED.remove(player)' in alarm and 'start.entity().get() == physical' in alarm
assert 'ReinforcementResult.UNCERTAIN) { throttle.used(level, eye); return; }' in alarm
assert 'ReinforcementResult.SKIPPED) { mob.discard(); continue; }' in alarm
print('check_relay_alarm_overlay: PASS (source structure only)')
