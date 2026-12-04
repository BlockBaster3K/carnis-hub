package com.carnis.mod.event;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.EyeRelayBlock;
import com.carnis.mod.block.NeuralMossBlock;
import com.carnis.mod.block.entity.EyeRelayBlockEntity;
import com.carnis.mod.block.entity.HiveEyeBlockEntity;
import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.entity.*;
import com.carnis.mod.entity.ai.CarnisFeedingGoal;
import com.carnis.mod.entity.ai.HiveRelayDefenseGoal;
import com.carnis.mod.entity.ai.HiveSwarmCoordinator;
import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.init.ModEntities;
import com.carnis.mod.economy.HiveAlarmEconomy;
import com.carnis.mod.economy.EyeEconomy;
import com.carnis.mod.economy.HiveSpendJournal;
import com.carnis.mod.world.*;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.event.entity.ProjectileImpactEvent;
import net.minecraftforge.event.entity.living.LivingHurtEvent;
import net.minecraftforge.event.entity.living.LivingDestroyBlockEvent;
import net.minecraftforge.event.entity.player.PlayerInteractEvent;
import net.minecraftforge.event.level.BlockEvent;
import net.minecraftforge.event.level.ExplosionEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import java.util.*;
import java.lang.ref.WeakReference;
import java.util.function.BooleanSupplier;

/** Attack -> owning heart/nexus -> a connected eye -> four available defenders. */
@Mod.EventBusSubscriber(modid = CarnisMod.MOD_ID, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class HiveRelayAlarm {
    private static final int RADIUS = 32, GROUP = 4, CAP = 8;
    // Short-lived START/BREAK deduplication must not survive reload or a block entity replacement.
    // Weak keys and weak world/entity references avoid retaining disconnected players or worlds.
    private static final Map<Player, Started> STARTED = new WeakHashMap<>();
    private record Started(WeakReference<ServerLevel> level, BlockPos pos, Block block,
                           WeakReference<Object> entity, long tick) { }
    private static Object sourceEntity(ServerLevel level, BlockPos pos, BlockState state) {
        BlockPos base = state.is(ModBlocks.EYE_RELAY.get()) && state.getValue(EyeRelayBlock.UPPER) ? pos.below() : pos;
        return level.hasChunkAt(base) ? level.getBlockEntity(base) : null;
    }
    private static void clearOldBreakTags(Player player) {
        var tag = player.getPersistentData();
        tag.remove("carnis:relay_break_tick"); tag.remove("carnis:relay_break_pos"); tag.remove("carnis:relay_break_dim");
    }
    private HiveRelayAlarm() { }
    private static boolean attacker(LivingEntity e) {
        return e.isAlive() && !e.isSpectator() && (!(e instanceof Player p) || !p.isCreative())
                && !NeuroArmorEventHandler.isHiveEntity(e);
    }
    private static boolean organ(BlockState s) {
        return s.is(ModBlocks.PULSING_HEART.get()) || s.is(ModBlocks.HIVE_EYE.get())
                || s.is(ModBlocks.ALL_SEEING_EYE.get()) || s.is(ModBlocks.EYE_RELAY.get())
                || s.is(ModBlocks.SYNAPTIC_PYLON.get()) || s.is(ModBlocks.STOMACH_POOL.get())
                || s.is(ModBlocks.ABYSSAL_MAW.get()) || s.is(ModBlocks.NERVE_PILLAR.get())
                || s.is(ModBlocks.NERVE_DOME_CORE.get()) || s.is(ModBlocks.NERVE_DOME_SHELL.get())
                || s.is(ModBlocks.SENTINEL_SPIRE.get()) || s.is(ModBlocks.THORN_WHIP.get())
                || s.is(ModBlocks.THORN_WHIP_TIP.get()) || s.is(ModBlocks.INCUBATION_CYST.get())
                || s.is(ModBlocks.SYNAPSE_NODE.get()) || s.is(ModBlocks.HIVE_MEMBRANE.get())
                || s.is(ModBlocks.RIB_BARRICADE.get()) || s.is(ModBlocks.SPORE_BLOOMER.get())
                || s.is(ModBlocks.FLESH_BULB.get()) || s.is(ModBlocks.PUSTULE_CLUSTER.get())
                || s.is(ModBlocks.SINEW_SPIKES.get()) || s.is(ModBlocks.SPORE_SPROUT.get())
                || s.is(ModBlocks.GASTRIC_ACID.get());
    }
    @SubscribeEvent(priority = EventPriority.LOWEST)
    public static void start(PlayerInteractEvent.LeftClickBlock event) {
        if (event.getAction() != PlayerInteractEvent.LeftClickBlock.Action.START
                || !(event.getLevel() instanceof ServerLevel level)) return;
        Player player = event.getEntity(); STARTED.remove(player); clearOldBreakTags(player);
        if (event.isCanceled()) return;
        BlockPos pos = event.getPos(); BlockState state = level.getBlockState(pos);
        if (!organ(state) || !attacker(player)) return;
        Object physical = sourceEntity(level, pos, state);
        if (!fromBlock(level, pos, player)) return;
        // Callbacks during dispatch may have changed the block even if an alert was sent.
        if (physical != null && level.hasChunkAt(pos) && level.getBlockState(pos).is(state.getBlock())
                && sourceEntity(level, pos, level.getBlockState(pos)) == physical)
            STARTED.put(player, new Started(new WeakReference<>(level), pos.immutable(), state.getBlock(),
                    new WeakReference<>(physical), level.getGameTime()));
    }
    @SubscribeEvent(priority = EventPriority.LOWEST)
    public static void broken(BlockEvent.BreakEvent event) {
        if (!(event.getLevel() instanceof ServerLevel level)) return;
        Player player = event.getPlayer(); Started start = STARTED.remove(player); clearOldBreakTags(player);
        if (event.isCanceled() || !organ(event.getState())) return;
        long now = level.getGameTime(); Object physical = sourceEntity(level, event.getPos(), event.getState());
        boolean started = start != null && start.level().get() == level && start.pos().equals(event.getPos())
                && event.getState().is(start.block()) && physical != null
                && start.entity().get() == physical && now >= start.tick() && now - start.tick() <= 200;
        if (!started) fromBlock(level, event.getPos(), player);
    }
    @SubscribeEvent(priority = EventPriority.LOWEST)
    public static void impact(ProjectileImpactEvent event) {
        if (event.isCanceled() || !(event.getProjectile().level() instanceof ServerLevel level)
                || !(event.getProjectile().getOwner() instanceof LivingEntity source)
                || !(event.getRayTraceResult() instanceof BlockHitResult hit)) return;
        BlockPos pos = hit.getBlockPos();
        if (level.hasChunkAt(pos) && organ(level.getBlockState(pos))) fromBlock(level, pos, source);
    }
    @SubscribeEvent(priority = EventPriority.LOWEST)
    public static void explosion(ExplosionEvent.Detonate event) {
        if (!(event.getLevel() instanceof ServerLevel level)) return;
        LivingEntity source = event.getExplosion().getIndirectSourceEntity();
        if (source == null || !attacker(source)) return;
        // One signal per explosion: don't multiply a single attack by the number of blocks hit.
        for (BlockPos pos : event.getAffectedBlocks()) {
            if (level.hasChunkAt(pos) && organ(level.getBlockState(pos)) && fromBlock(level, pos, source)) break;
        }
    }
    @SubscribeEvent(priority = EventPriority.LOWEST)
    public static void mobBreak(LivingDestroyBlockEvent event) {
        if (!event.isCanceled() && event.getEntity().level() instanceof ServerLevel level && organ(event.getState()))
            fromBlock(level, event.getPos(), event.getEntity());
    }
    @SubscribeEvent(priority = EventPriority.LOWEST)
    public static void hurt(LivingHurtEvent event) {
        if (event.isCanceled() || event.getAmount() <= 0 || !(event.getEntity().level() instanceof ServerLevel level)
                || !(event.getSource().getEntity() instanceof LivingEntity source) || !attacker(source)) return;
        if (event.getEntity() instanceof CerebralNexusEntity nexus) {
            UUID hive = HiveAlarmEconomy.nexus(level, nexus);
            if (hive != null) dispatch(level, null, nexus, hive, source, () -> true);
        } else if (event.getEntity() instanceof HiveSentinelEntity guard) {
            UUID hive = HiveAlarmEconomy.member(level, guard);
            if (hive == null) return;
            BlockPos p = guard.getHeartPos();
            PulsingHeartBlockEntity heart = p != null && level.hasChunkAt(p)
                    && level.getBlockEntity(p) instanceof PulsingHeartBlockEntity h ? h : null;
            if (!hive.equals(HiveAlarmEconomy.heart(level, heart))) heart = null;
            CerebralNexusEntity nexus = heart != null ? heart.controllingNexus(level) : null;
            if (nexus == null && guard.getOriginNexus() != null
                    && level.getEntity(guard.getOriginNexus()) instanceof CerebralNexusEntity n && n.isAlive()) nexus = n;
            if (!hive.equals(HiveAlarmEconomy.nexus(level, nexus))) nexus = null;
            if (heart != null || nexus != null) dispatch(level, heart, nexus, hive, source, () -> hive.equals(HiveAlarmEconomy.member(level, guard)));
        }
    }
    private static boolean fromBlock(ServerLevel level, BlockPos pos, LivingEntity source) {
        if (!attacker(source) || !level.hasChunkAt(pos)) return false;
        BlockState state = level.getBlockState(pos);
        if (state.is(ModBlocks.EYE_RELAY.get())) {
            BlockPos base = state.getValue(EyeRelayBlock.UPPER) ? pos.below() : pos;
            if (!level.hasChunkAt(base) || !(level.getBlockEntity(base) instanceof EyeRelayBlockEntity relay)
                    || relay.eyePos() == null || relay.economicEyeInstance() == null || !EyeRelayBlock.isComplete(level, base)) return false;
            BlockPos eye = relay.eyePos();
            var binding = EyeEconomy.binding(level, eye);
            if (binding == null || !binding.instance().equals(relay.economicEyeInstance())) return false;
            var net = EyeRelayNetwork.get(level);
            boolean great = level.getBlockState(eye).is(ModBlocks.ALL_SEEING_EYE.get());
            int slot = relay.slot(); UUID token = relay.token();
            BooleanSupplier relayValid = () -> level.hasChunkAt(base) && level.getBlockEntity(base) == relay
                    && EyeRelayBlock.isComplete(level, base) && eye.equals(relay.eyePos()) && slot == relay.slot()
                    && Objects.equals(token, relay.token()) && binding.instance().equals(relay.economicEyeInstance())
                    && net.enabled(level, eye, slot, base, token) && net.activeEye(level, eye, great) > 0;
            if (!relayValid.getAsBoolean()) return false;
            return alertEye(level, eye, binding.hive(), binding.instance(), source, relayValid);
        }
        if (state.is(ModBlocks.HIVE_EYE.get()) || state.is(ModBlocks.ALL_SEEING_EYE.get())) {
            var binding = EyeEconomy.binding(level, pos);
            boolean great = state.is(ModBlocks.ALL_SEEING_EYE.get());
            return binding != null && EyeRelayNetwork.get(level).activeEye(level, pos, great) > 0
                    && alertEye(level, pos, binding.hive(), binding.instance(), source,
                            () -> EyeRelayNetwork.get(level).activeEye(level, pos, great) > 0);
        }
        if (state.is(ModBlocks.PULSING_HEART.get()) && level.getBlockEntity(pos) instanceof PulsingHeartBlockEntity heart) {
            UUID hive = HiveAlarmEconomy.heart(level, heart);
            if (hive == null) return false;
            CerebralNexusEntity nexus = heart.controllingNexus(level);
            if (!hive.equals(HiveAlarmEconomy.nexus(level, nexus))) nexus = null;
            return dispatch(level, heart, nexus, hive, source, () -> true);
        }
        // Only verified single-block organs, never assign ownership from a nearby heart.
        var organ = HiveAlarmEconomy.organSource(level, pos);
        if (organ == null) return false;
        UUID hive = organ.binding().hive();
        var hearts = new ArrayList<>(HiveNetwork.get(level).positions(HiveNetwork.Kind.HEART, pos, 32));
        hearts.sort(Comparator.comparingDouble((BlockPos p) -> p.distSqr(pos)).thenComparingLong(BlockPos::asLong));
        for (BlockPos heartPos : hearts) {
            if (!HiveAlarmEconomy.organMatches(level, pos, organ)) return false;
            if (!level.hasChunkAt(heartPos) || !(level.getBlockEntity(heartPos) instanceof PulsingHeartBlockEntity heart)
                    || !hive.equals(HiveAlarmEconomy.heart(level, heart))) continue;
            CerebralNexusEntity nexus = heart.controllingNexus(level);
            if (!hive.equals(HiveAlarmEconomy.nexus(level, nexus))) nexus = null;
            if (dispatch(level, heart, nexus, hive, source, () -> HiveAlarmEconomy.organMatches(level, pos, organ))) return true;
        }
        return false;
    }
    private static boolean defender(Mob m) {
        return m instanceof InfectedZombieEntity || m instanceof InfectedSkeletonEntity
                || m instanceof InfectedSpiderEntity || m instanceof InfectedCreeperEntity
                || m instanceof SecondWaveInfectedEntity;
    }
    private static boolean dispatch(ServerLevel level, PulsingHeartBlockEntity heart, CerebralNexusEntity nexus, UUID hive, LivingEntity source, BooleanSupplier sourceValid) {
        BooleanSupplier valid = () -> sourceValid.getAsBoolean() && attacker(source) && hive != null
                && (heart != null || nexus != null) && (heart == null || hive.equals(HiveAlarmEconomy.heart(level, heart)))
                && (nexus == null || hive.equals(HiveAlarmEconomy.nexus(level, nexus)));
        if (!valid.getAsBoolean()) return false;
        BlockPos center = nexus != null ? nexus.blockPosition() : heart.getBlockPos();
        UUID id = nexus == null ? null : nexus.getUUID(); BlockPos hp = heart == null ? null : heart.getBlockPos();
        List<BlockPos> eyes = new ArrayList<>(); HiveNetwork network = HiveNetwork.get(level);
        for (HiveNetwork.Kind kind : new HiveNetwork.Kind[]{HiveNetwork.Kind.EYE, HiveNetwork.Kind.ALL_SEEING_EYE}) {
            eyes.addAll(network.positions(kind, center, nexus != null ? 96 : 32));
            if (hp != null && nexus != null) eyes.addAll(network.positions(kind, hp, 32));
        }
        eyes.sort(Comparator.comparingDouble((BlockPos p) -> p.distSqr(center)).thenComparingLong(BlockPos::asLong));
        for (BlockPos eye : eyes) {
            if (!valid.getAsBoolean()) return false;
            if (!level.hasChunkAt(eye)) continue;
            BlockState s = level.getBlockState(eye); boolean great = s.is(ModBlocks.ALL_SEEING_EYE.get());
            if (!great && !s.is(ModBlocks.HIVE_EYE.get())) continue;
            var binding = EyeEconomy.binding(level, eye);
            if (binding == null || !hive.equals(binding.hive()) || !EyeRelayNetwork.get(level).linkedTo(level, eye, great, hp, id)) continue;
            if (alertEye(level, eye, hive, binding.instance(), source,
                    () -> valid.getAsBoolean() && EyeRelayNetwork.get(level).linkedTo(level, eye, great, hp, id))) return true;
        }
        return false;
    }
    private static boolean alertEye(ServerLevel level, BlockPos eye, UUID hive, UUID instance, LivingEntity source, BooleanSupplier sourceValid) {
        if (!attacker(source) || !sourceValid.getAsBoolean() || !HiveAlarmEconomy.eyeMatches(level, eye, hive, instance)) return false;
        var tag = source.getPersistentData(); long now = level.getGameTime();
        if (tag.contains("carnis:relay_alarm_tick") && tag.getLong("carnis:relay_alarm_eye") == eye.asLong()
                && level.dimension().location().toString().equals(tag.getString("carnis:relay_alarm_dim"))
                && now >= tag.getLong("carnis:relay_alarm_tick") && now - tag.getLong("carnis:relay_alarm_tick") < 8) return true;
        tag.putLong("carnis:relay_alarm_tick", now); tag.putLong("carnis:relay_alarm_eye", eye.asLong());
        tag.putString("carnis:relay_alarm_dim", level.dimension().location().toString());
        respond(level, eye, hive, instance, source, () -> attacker(source) && sourceValid.getAsBoolean()); return true;
    }
    private static void respond(ServerLevel level, BlockPos eye, UUID hive, UUID instance, LivingEntity source, BooleanSupplier sourceValid) {
        if (!sourceValid.getAsBoolean() || !HiveAlarmEconomy.eyeMatches(level, eye, hive, instance)) return;
        Vec3 center = Vec3.atCenterOf(eye); BlockPos destination = source.blockPosition().immutable();
        List<Mob> nearby = level.getEntitiesOfClass(Mob.class, new AABB(eye).inflate(RADIUS),
                m -> m.isAlive() && m.position().distanceToSqr(center) <= RADIUS * RADIUS);
        nearby.sort(Comparator.comparingDouble(m -> m.distanceToSqr(center)));
        int count = 0, hiveCount = 0;
        for (Mob m : nearby) {
            if (!sourceValid.getAsBoolean() || !HiveAlarmEconomy.eyeMatches(level, eye, hive, instance)) return;
            if (NeuralMossBlock.isHive(m)) hiveCount++;
            if (count >= GROUP || !defender(m) || !hive.equals(HiveAlarmEconomy.member(level, m)) || HiveRelayDefenseGoal.ordered(m)
                    || m.getTarget() != null && m.getTarget().isAlive() && m.getTarget() != source
                    || m.getPersistentData().contains(CarnisFeedingGoal.DEADLINE)
                    || !HiveSwarmCoordinator.validTarget(m, source)) continue;
            HiveRelayDefenseGoal.order(m, level, destination, source); count++;
        }
        HiveRelayAlarmData throttle = HiveRelayAlarmData.get(level);
        if (count >= GROUP || hiveCount >= CAP || !throttle.ready(level, eye)) return;
        // The existing eye spawn distribution, restricted to infected capable of following this order.
        List<Mob> candidates = new ArrayList<>();
        for (int i = 0; i < 4; i++) candidates.add(ModEntities.INFECTED_ZOMBIE.get().create(level));
        for (int i = 0; i < 2; i++) candidates.add(ModEntities.INFECTED_SPIDER.get().create(level));
        candidates.add(ModEntities.INFECTED_SKELETON.get().create(level));
        candidates.removeIf(Objects::isNull); Collections.shuffle(candidates, new Random(level.random.nextLong()));
        boolean spawned = false;
        for (Mob mob : candidates) {
            if (count >= GROUP || hiveCount >= CAP || !sourceValid.getAsBoolean() || !HiveAlarmEconomy.eyeMatches(level, eye, hive, instance)) break;
            HiveSpendJournal.Action action = mob instanceof InfectedZombieEntity ? HiveSpendJournal.Action.REINFORCEMENT_LIGHT
                    : mob instanceof InfectedSpiderEntity || mob instanceof InfectedSkeletonEntity ? HiveSpendJournal.Action.REINFORCEMENT_HEAVY : null;
            if (action == null) continue;
            BlockPos spot = HiveEyeBlockEntity.findReinforcementSpawnPos(level, eye, mob);
            if (spot == null) continue;
            mob.finalizeSpawn(level, level.getCurrentDifficultyAt(spot), MobSpawnType.EVENT, null, null);
            if (!level.noCollision(mob) || !sourceValid.getAsBoolean() || !HiveAlarmEconomy.eyeMatches(level, eye, hive, instance)) continue;
            final EyeEconomy.ReinforcementResult outcome;
            try { outcome = EyeEconomy.reinforce(level, eye, mob, action, hive, instance, sourceValid); }
            catch (RuntimeException failure) {
                // Insertion may have happened: do not discard, refund, or retry it.
                CarnisMod.LOGGER.info("[CarnisEconomy] event=alarm_spawn_uncertain eye={} hive={} child={} reason={}", eye, hive, mob.getUUID(), failure.toString());
                throttle.used(level, eye); return;
            }
            if (outcome == EyeEconomy.ReinforcementResult.UNCERTAIN) { throttle.used(level, eye); return; }
            if (outcome == EyeEconomy.ReinforcementResult.SKIPPED) { mob.discard(); continue; }
            HiveRelayDefenseGoal.order(mob, level, destination, source); count++; hiveCount++; spawned = true;
        }
        if (spawned) throttle.used(level, eye);
    }
}
