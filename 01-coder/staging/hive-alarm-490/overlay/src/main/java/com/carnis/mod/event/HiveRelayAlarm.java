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
import com.carnis.mod.world.*;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.block.state.BlockState;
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

/** Attack -> owning heart/nexus -> a connected eye -> four available defenders. */
@Mod.EventBusSubscriber(modid = CarnisMod.MOD_ID, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class HiveRelayAlarm {
    private static final int RADIUS = 32, GROUP = 4, CAP = 8;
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
        if (!event.isCanceled() && event.getAction() == PlayerInteractEvent.LeftClickBlock.Action.START
                && event.getLevel() instanceof ServerLevel level && organ(level.getBlockState(event.getPos()))) {
            Player player = event.getEntity();
            if (!attacker(player)) return;
            var tag = player.getPersistentData();
            tag.putLong("carnis:relay_break_pos", event.getPos().asLong());
            tag.putLong("carnis:relay_break_tick", level.getGameTime());
            tag.putString("carnis:relay_break_dim", level.dimension().location().toString());
            fromBlock(level, event.getPos(), player);
        }
    }
    @SubscribeEvent(priority = EventPriority.LOWEST)
    public static void broken(BlockEvent.BreakEvent event) {
        if (event.isCanceled() || !(event.getLevel() instanceof ServerLevel level) || !organ(event.getState())) return;
        Player player = event.getPlayer(); var tag = player.getPersistentData(); long now = level.getGameTime();
        boolean started = tag.contains("carnis:relay_break_tick") && tag.getLong("carnis:relay_break_pos") == event.getPos().asLong()
                && tag.getString("carnis:relay_break_dim").equals(level.dimension().location().toString())
                && now >= tag.getLong("carnis:relay_break_tick") && now - tag.getLong("carnis:relay_break_tick") <= 200;
        tag.remove("carnis:relay_break_tick"); tag.remove("carnis:relay_break_pos"); tag.remove("carnis:relay_break_dim");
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
            if (level.hasChunkAt(pos) && organ(level.getBlockState(pos))) { fromBlock(level, pos, source); break; }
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
            dispatch(level, null, nexus, source);
        } else if (event.getEntity() instanceof HiveSentinelEntity guard) {
            BlockPos p = guard.getHeartPos();
            PulsingHeartBlockEntity heart = p != null && level.hasChunkAt(p)
                    && level.getBlockEntity(p) instanceof PulsingHeartBlockEntity h ? h : null;
            CerebralNexusEntity nexus = heart != null ? heart.controllingNexus(level) : null;
            if (nexus == null && guard.getOriginNexus() != null
                    && level.getEntity(guard.getOriginNexus()) instanceof CerebralNexusEntity n && n.isAlive()) nexus = n;
            if (heart != null || nexus != null) dispatch(level, heart, nexus, source);
        }
    }
    private static void fromBlock(ServerLevel level, BlockPos pos, LivingEntity source) {
        if (!attacker(source)) return;
        BlockState state = level.getBlockState(pos);
        // The remote relay is often farther than 32 blocks from its own center.
        if (state.is(ModBlocks.EYE_RELAY.get())) {
            BlockPos base = state.getValue(EyeRelayBlock.UPPER) ? pos.below() : pos;
            if (level.getBlockEntity(base) instanceof EyeRelayBlockEntity relay && relay.eyePos() != null) {
                BlockPos eye = relay.eyePos();
                if (!level.hasChunkAt(eye)) return;
                boolean great = level.getBlockState(eye).is(ModBlocks.ALL_SEEING_EYE.get());
                EyeRelayNetwork net = EyeRelayNetwork.get(level);
                BlockPos hp = net.linkedHeart(level, eye, great); UUID id = net.linkedNexus(level, eye, great);
                PulsingHeartBlockEntity h = hp != null && level.hasChunkAt(hp)
                        && level.getBlockEntity(hp) instanceof PulsingHeartBlockEntity x ? x : null;
                CerebralNexusEntity n = h != null ? h.controllingNexus(level)
                        : id != null && level.getEntity(id) instanceof CerebralNexusEntity x && x.isAlive() ? x : null;
                if (h != null || n != null) dispatch(level, h, n, source);
            }
            return;
        }
        PulsingHeartBlockEntity heart = state.is(ModBlocks.PULSING_HEART.get())
                && level.getBlockEntity(pos) instanceof PulsingHeartBlockEntity h ? h : HiveNetwork.nearestHeart(level, pos, 32);
        CerebralNexusEntity nexus = heart != null ? heart.controllingNexus(level) : HiveCommand.resolveNexus(level, pos, null);
        if (heart != null || nexus != null) dispatch(level, heart, nexus, source);
    }
    private static boolean defender(Mob m) {
        return m instanceof InfectedZombieEntity || m instanceof InfectedSkeletonEntity
                || m instanceof InfectedSpiderEntity || m instanceof InfectedCreeperEntity
                || m instanceof SecondWaveInfectedEntity;
    }
    private static void dispatch(ServerLevel level, PulsingHeartBlockEntity heart, CerebralNexusEntity nexus, LivingEntity source) {
        BlockPos center = nexus != null ? nexus.blockPosition() : heart.getBlockPos();
        UUID id = nexus == null ? null : nexus.getUUID(); BlockPos hp = heart == null ? null : heart.getBlockPos();
        List<BlockPos> eyes = new ArrayList<>(); HiveNetwork network = HiveNetwork.get(level);
        for (HiveNetwork.Kind kind : new HiveNetwork.Kind[]{HiveNetwork.Kind.EYE, HiveNetwork.Kind.ALL_SEEING_EYE})
            {
                eyes.addAll(network.positions(kind, center, nexus != null ? 96 : 32));
                if (hp != null && nexus != null) eyes.addAll(network.positions(kind, hp, 32));
            }
        eyes.sort(Comparator.comparingDouble((BlockPos p) -> p.distSqr(center)).thenComparingLong(BlockPos::asLong));
        for (BlockPos eye : eyes) {
            if (!level.hasChunkAt(eye)) continue;
            BlockState s = level.getBlockState(eye); boolean great = s.is(ModBlocks.ALL_SEEING_EYE.get());
            if (!great && !s.is(ModBlocks.HIVE_EYE.get())) continue;
            if (!EyeRelayNetwork.get(level).linkedTo(level, eye, great, hp, id)) continue;
            var tag = source.getPersistentData(); long now = level.getGameTime();
            if (tag.contains("carnis:relay_alarm_tick") && tag.getLong("carnis:relay_alarm_eye") == eye.asLong()
                    && level.dimension().location().toString().equals(tag.getString("carnis:relay_alarm_dim"))
                    && now >= tag.getLong("carnis:relay_alarm_tick") && now - tag.getLong("carnis:relay_alarm_tick") < 8) return;
            tag.putLong("carnis:relay_alarm_tick", now); tag.putLong("carnis:relay_alarm_eye", eye.asLong());
            tag.putString("carnis:relay_alarm_dim", level.dimension().location().toString());
            respond(level, eye, source); return;
        }
    }
    private static void respond(ServerLevel level, BlockPos eye, LivingEntity source) {
        Vec3 center = Vec3.atCenterOf(eye); BlockPos destination = source.blockPosition().immutable();
        List<Mob> nearby = level.getEntitiesOfClass(Mob.class, new AABB(eye).inflate(RADIUS),
                m -> m.isAlive() && m.position().distanceToSqr(center) <= RADIUS * RADIUS);
        nearby.sort(Comparator.comparingDouble(m -> m.distanceToSqr(center)));
        int count = 0, hiveCount = 0;
        for (Mob m : nearby) {
            if (NeuralMossBlock.isHive(m)) hiveCount++;
            if (count >= GROUP || !defender(m) || HiveRelayDefenseGoal.ordered(m)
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
        CarnisWorldData biomass = CarnisWorldData.get(level); boolean spawned = false;
        for (Mob mob : candidates) {
            if (count >= GROUP || hiveCount >= CAP) break;
            long cost = ((BiomassValued) mob).getBiomassValue();
            if (cost <= 0 || biomass.getBiomassPoints() < cost) continue;
            BlockPos spot = HiveEyeBlockEntity.findReinforcementSpawnPos(level, eye, mob);
            if (spot == null) continue;
            mob.finalizeSpawn(level, level.getCurrentDifficultyAt(spot), MobSpawnType.EVENT, null, null);
            if (!level.noCollision(mob) || !biomass.tryConsumeBiomassPoints(cost)) continue;
            if (!level.addFreshEntity(mob)) { biomass.addBiomassPoints(cost); continue; }
            HiveRelayDefenseGoal.order(mob, level, destination, source); count++; hiveCount++; spawned = true;
        }
        if (spawned) throttle.used(level, eye);
    }
}
