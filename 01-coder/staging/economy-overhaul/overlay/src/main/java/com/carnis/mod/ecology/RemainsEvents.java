package com.carnis.mod.ecology;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.entity.AssimilatingMob;
import com.carnis.mod.entity.BiomassMaggotEntity;
import com.carnis.mod.entity.HivemindLinkedMob;
import com.carnis.mod.event.IncubationEvents;
import com.carnis.mod.event.InfectionHandler;
import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.init.ModEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.event.ForgeEventFactory;
import net.minecraftforge.event.entity.living.LivingDeathEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

@Mod.EventBusSubscriber(modid = CarnisMod.MOD_ID, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class RemainsEvents {
    private RemainsEvents() { }
    private record Pending(Mob victim, java.util.UUID prey, Entity killer) { }
    private static final java.util.Map<ServerLevel, java.util.Map<java.util.UUID, Pending>> PENDING = new java.util.WeakHashMap<>();
    @SubscribeEvent(priority = EventPriority.LOWEST)
    public static void onDeath(LivingDeathEvent event) {
        if (event.isCanceled() || !(event.getEntity() instanceof Mob victim)
                || !(victim.level() instanceof ServerLevel level)) return;
        if (victim.isRemoved() || level.getEntity(victim.getUUID()) != victim) return;
        Entity killer = event.getSource().getEntity();
        if ((killer instanceof HivemindLinkedMob || killer instanceof AssimilatingMob)
                && (killer.level() != level || level.getEntity(killer.getUUID()) != killer)) return;
        if (!(killer instanceof HivemindLinkedMob) && !(killer instanceof AssimilatingMob)
                && victim.getPersistentData().getInt(InfectionHandler.STAGE) != 4
                && !victim.getPersistentData().getBoolean(InfectionHandler.ENVIRONMENT_INFECTED)) return;
        PENDING.computeIfAbsent(level, ignored -> new java.util.HashMap<>())
                .putIfAbsent(victim.getUUID(), new Pending(victim, victim.getUUID(), killer));
    }
    @SubscribeEvent
    public static void onLevelTick(net.minecraftforge.event.TickEvent.LevelTickEvent event) {
        if (event.phase != net.minecraftforge.event.TickEvent.Phase.END || !(event.level instanceof ServerLevel level)) return;
        var pending = PENDING.remove(level);
        if (pending == null) return;
        for (var item : pending.values()) {
            Mob victim = item.victim();
            if (!confirmedDying(level, victim, item.prey())) {
                CarnisMod.LOGGER.info("[CarnisEconomy] event=remains_rejected prey={} reason=not_dying", victim.getUUID());
                continue;
            }
            createRemains(level, victim, item.prey(), item.killer());
        }
    }
    @SubscribeEvent
    public static void onUnload(net.minecraftforge.event.level.LevelEvent.Unload event) {
        if (event.getLevel() instanceof ServerLevel level) PENDING.remove(level);
    }
    private static boolean confirmedDying(ServerLevel level, Mob victim, java.util.UUID prey) {
        return !victim.isRemoved() && !victim.isAlive() && victim.getPose() == net.minecraft.world.entity.Pose.DYING
                && victim.level() == level && prey.equals(victim.getUUID()) && level.getEntity(prey) == victim;
    }
    private static void createRemains(ServerLevel level, Mob victim, java.util.UUID prey, Entity killer) {
        boolean hiveKill = killer instanceof HivemindLinkedMob || killer instanceof AssimilatingMob;
        boolean decomposition = victim.getPersistentData().getInt(InfectionHandler.STAGE) == 4
                && IncubationEvents.supportsIncubation(victim) && !IncubationEvents.hasOwner(victim)
                && !IncubationEvents.isHostileHost(victim);
        // Заражение от блоков улья: останки, но без личинок (TENDRIL_INFECTED не ставилась —
        // см. InfectionHandler.beginEnvironment).
        boolean environmentRupture = victim.getPersistentData().getBoolean(InfectionHandler.ENVIRONMENT_INFECTED);
        boolean rupture = decomposition || environmentRupture;
        if ((!hiveKill && !rupture) || !ForgeEventFactory.getMobGriefingEvent(level, victim)
                || !confirmedDying(level, victim, prey)) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=remains_rejected prey={} reason=griefing_or_death_validation", prey);
            return;
        }
        if (decomposition && !hiveKill && IncubationEvents.isNewAnimalHost(victim)
                && level.random.nextFloat() >= 0.4F) return;
        if (victim.getPersistentData().getBoolean("carnis:remains_created")) return;
        BlockPos base = victim.blockPosition();
        BlockPos placed = null;
        BlockState remains = ModBlocks.BIOMASS_REMAINS.get().defaultBlockState();
        // Prefer the victim's column, then try immediate horizontal neighbours.
        // Keep the search bounded and use the same loaded/empty/survival/claim
        // checks on every candidate; never replace vegetation or other blocks.
        int[][] offsets = {{0,0}, {1,0}, {-1,0}, {0,1}, {0,-1},
                {1,1}, {1,-1}, {-1,1}, {-1,-1}};
        siteSearch: for (int[] offset : offsets) for (int dy : new int[]{0, -1, 1}) {
            BlockPos pos = base.offset(offset[0], dy, offset[1]);
            if (level.isOutsideBuildHeight(pos) || !level.hasChunkAt(pos) || !level.hasChunkAt(pos.below())) continue;
            if (level.isEmptyBlock(pos) && level.getBlockEntity(pos) == null && remains.canSurvive(level, pos)
                    && com.carnis.mod.economy.DestructionFence.allowed(level, pos)
                    && confirmedDying(level, victim, prey) && !victim.getPersistentData().getBoolean("carnis:remains_created")
                    && level.isEmptyBlock(pos) && level.getBlockEntity(pos) == null) {
                // Reserve the attempt before callbacks: reentrant death handlers cannot place another block.
                // A failed/throwing world mutation remains uncertain and is not retried automatically.
                victim.getPersistentData().putBoolean("carnis:remains_created", true);
                try {
                    if (!level.setBlockAndUpdate(pos, remains)) {
                        CarnisMod.LOGGER.info("[CarnisEconomy] event=remains_uncertain prey={} pos={} reason=placement_rejected world_save_atomic=false", prey, pos);
                        return;
                    }
                } catch (RuntimeException failure) {
                    CarnisMod.LOGGER.info("[CarnisEconomy] event=remains_uncertain prey={} pos={} reason=placement_exception detail={} world_save_atomic=false", prey, pos, failure.toString());
                    return;
                }
                placed = pos;
                break siteSearch;
            }
        }
        if (placed == null) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=remains_rejected prey={} pos={} reason=no_safe_loaded_empty_site", prey, base);
            return;
        }
        // Callbacks during placement may replace the block or victim, revive/move the victim,
        // or create a claim. Never attach payable provenance to such an uncertain result.
        if (!confirmedDying(level, victim, prey) || !victim.blockPosition().equals(base)
                || !level.hasChunkAt(placed) || !level.getBlockState(placed).is(ModBlocks.BIOMASS_REMAINS.get())
                || !com.carnis.mod.economy.DestructionFence.allowed(level, placed)) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=remains_uncertain prey={} pos={} reason=post_place_changed world_save_atomic=false", prey, placed);
            return;
        }
        boolean provenance = level.getBlockEntity(placed) instanceof com.carnis.mod.block.entity.BiomassRemainsBlockEntity remainsEntity
                && remainsEntity.markVictim(level, victim);
        CarnisMod.LOGGER.info("[CarnisEconomy] event=remains_created prey={} pos={} provenance={}", victim.getUUID(), placed, provenance);
        // Личинки рождаются ТОЛЬКО если моб был прежде заражён щупальцем;
        // иначе — только останки. По решению владельца: разложение заражённого
        // щупальцем моба тоже даёт личинок, а дротик-инокулятор — нет.
        boolean tendrilInfected = victim.getPersistentData().getBoolean(InfectionHandler.TENDRIL_INFECTED);
        if ((hiveKill || decomposition) && tendrilInfected && !(victim instanceof Enemy)) {
            int count = 2 + level.random.nextInt(2);
            for (int i = 0; i < count; i++) {
                BiomassMaggotEntity maggot = ModEntities.BIOMASS_MAGGOT.get().create(level);
                if (maggot == null) continue;
                double angle = i * Math.PI * 2.0D / count;
                maggot.moveTo(placed.getX() + .5D + Math.cos(angle) * .6D, placed.getY(),
                        placed.getZ() + .5D + Math.sin(angle) * .6D, level.random.nextFloat() * 360F, 0);
                if (level.noCollision(maggot)) {
                    maggot.setPersistenceRequired();
                    var id = com.carnis.mod.economy.HiveNodeIdentity.readEntity(victim.getPersistentData(), victim.getUUID());
                    if (!id.isValid() || !id.isBound()
                            && !com.carnis.mod.economy.LegacyMemberFence.allowed(level, victim)) continue;
                    if (com.carnis.mod.economy.TendrilInoculation.unresolved(victim)) continue;
                    if (id.isBound() && !com.carnis.mod.economy.HiveFocusGame.inherit(level, victim, maggot)) continue;
                    if (!level.addFreshEntity(maggot) && id.isBound()
                            && !com.carnis.mod.economy.HiveFocusGame.forgetUnspawned(level, id.hive(), maggot))
                        throw new IllegalStateException("cannot unbind rejected maggot birth");
                }
            }
        }
    }
}
