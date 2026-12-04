from pathlib import Path
p=Path(__file__).resolve().parents[1] / 'overlay/src/main/java/com/carnis/mod/event'
s=(p/'LegacyKillSettlement.java').read_text()
body=s.split('public static void onLivingDeath(',1)[1].split('    @SubscribeEvent\n    public static void onLevelTick',1)[0]
assert '@Mod.EventBusSubscriber(modid = CarnisMod.MOD_ID, bus = Mod.EventBusSubscriber.Bus.FORGE)' in s
assert '@SubscribeEvent(priority = EventPriority.LOWEST)' in s
assert 'onLivingDeath(' not in (p/'CarnisEvents.java').read_text()
assert 'event.isCanceled()' in body
assert body.count('AcceptedLegacyKillQueue.enqueue') == 3
assert body.count('getPlayerList().getPlayer(player.getUUID()) == player && canAwardBiomass(player)') == 2
assert '() -> com.carnis.mod.economy.LegacyMemberFence.allowed(level, livingKiller)' in body
assert 'AcceptedLegacyKillQueue.drain(level)' in s and 'AcceptedLegacyKillQueue.unload(level)' in s
assert 'awardBiomass(player,amount)' in body and 'awardBiomass(player,total)' in body
print('check_legacy_kill_overlay: PASS (source structure only)')
