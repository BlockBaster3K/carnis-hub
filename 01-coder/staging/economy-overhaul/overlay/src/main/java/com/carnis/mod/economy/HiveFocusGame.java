package com.carnis.mod.economy;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.UUID;

/** Experimental natural tendril -> host -> infected mob -> heart lineage.
 * The focus position is a logical claim, not a physical block. World entity,
 * chunk and economy files are not a single crash-atomic transaction. */
public final class HiveFocusGame {
    public static final String NATURAL_SOURCE = "carnis:economy_natural_source";
    private HiveFocusGame() { }

    private static UUID derived(String prefix, UUID source) {
        return UUID.nameUUIDFromBytes(("carnis:focus:" + prefix + ":" + source).getBytes(StandardCharsets.UTF_8));
    }
    private static boolean validMember(HiveEconomyData data, LivingEntity entity, UUID hive) {
        var identity = HiveNodeIdentity.readEntity(entity.getPersistentData(), entity.getUUID());
        var registered = data.entity(entity.getUUID());
        return identity.isValid() && hive.equals(identity.hive()) && registered != null
                && registered.kind() == HiveOwnership.EntityKind.MEMBER && hive.equals(registered.hive());
    }
    private static boolean bind(HiveEconomyData data, LivingEntity entity, UUID hive) {
        if (!data.hasHive(hive) || data.hasPendingPromotion(hive) || !entity.isAlive() || entity.isRemoved()) return false;
        var identity = HiveNodeIdentity.readEntity(entity.getPersistentData(), entity.getUUID());
        var prior = data.entity(entity.getUUID());
        if (!identity.isValid() || identity.hive() != null && !hive.equals(identity.hive())
                || prior != null && (prior.kind() != HiveOwnership.EntityKind.MEMBER || !hive.equals(prior.hive()))) return false;
        if (!data.bindEntity(entity.getUUID(), hive, HiveOwnership.EntityKind.MEMBER)
                || !identity.bind(hive, entity.getUUID())) return false;
        identity.write(entity.getPersistentData());
        return true;
    }
    /** Only called for a successful inoculation by an explicitly natural seed. */
    public static boolean infect(ServerLevel level, UUID source, LivingEntity host, BlockPos origin) {
        if (!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        if (source == null || !host.isAlive() || host.isRemoved() || !level.hasChunkAt(origin)) return false;
        try {
            HiveEconomyData data = HiveEconomyStore.openOrInitializeNewWorld(level);
            var existing = data.starter(source);
            UUID hive = derived("hive", source);
            var hostIdentity = HiveNodeIdentity.readEntity(host.getPersistentData(), host.getUUID());
            var prior = data.entity(host.getUUID());
            if (!hostIdentity.isValid() || hostIdentity.hive() != null && !hive.equals(hostIdentity.hive())
                    || prior != null && (prior.kind() != HiveOwnership.EntityKind.MEMBER || !hive.equals(prior.hive()))) return false;
            if (existing == null) {
                String area = NaturalSeedArea.check(level, origin, data, source);
                if (!"ok".equals(area)) {
                    CarnisMod.LOGGER.info("[CarnisEconomy] event=focus_rejected source={} pos={} reason={}", source, origin, area);
                    return false;
                }
                var plan = new HiveStarterJournal.Plan(source, hive, origin.asLong(), derived("anchor", source));
                var result = data.startFocusDurably(plan);
                if (result != HiveStarterJournal.Result.APPLIED && result != HiveStarterJournal.Result.ALREADY_APPLIED) {
                    CarnisMod.LOGGER.info("[CarnisEconomy] event=focus_rejected source={} pos={} reason={}", source, origin, result);
                    return false;
                }
                CarnisMod.LOGGER.info("[CarnisEconomy] event=focus_created source={} hive={} pos={} grant=150 reserve=0", source, hive, origin);
            } else if (!hive.equals(existing.plan().hive())) return false;
            boolean ok = bind(data, host, hive);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=focus_infect source={} hive={} host={} success={}", source, hive, host.getUUID(), ok);
            return ok;
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=focus_error source={} pos={} reason={}", source, origin, failure.toString());
            return false;
        }
    }
    /** The caller must have created child from this exact host. */
    public static boolean inherit(ServerLevel level, LivingEntity parent, LivingEntity child) {
        if (!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        var identity = HiveNodeIdentity.readEntity(parent.getPersistentData(), parent.getUUID());
        if (!identity.isValid() || !identity.isBound() || parent.getUUID().equals(child.getUUID())) return false;
        try {
            var data = HiveEconomyStore.attachExisting(level);
            UUID hive = identity.hive();
            if (!validMember(data, parent, hive)) return false;
            boolean ok = bind(data, child, hive);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=inherit parent={} child={} hive={} success={}", parent.getUUID(), child.getUUID(), hive, ok);
            return ok;
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=inherit_error parent={} child={} reason={}", parent.getUUID(), child.getUUID(), failure.toString());
            return false;
        }
    }
    /** Resolve only an explicitly registered member, never by proximity. */
    public static UUID memberHive(ServerLevel level, LivingEntity member) {
        var id = HiveNodeIdentity.readEntity(member.getPersistentData(), member.getUUID());
        if (!id.isValid() || !id.isBound()) return null;
        try {
            var data = HiveEconomyStore.attachExisting(level);
            return validMember(data, member, id.hive()) ? id.hive() : null;
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=member_lookup_error member={} reason={}", member.getUUID(), failure.toString());
            return null;
        }
    }
    /** Caller proves the entity was created by a validated hive-owned source. */
    public static boolean bindProduced(ServerLevel level, UUID hive, LivingEntity child) {
        if (!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        try {
            boolean ok = bind(HiveEconomyStore.attachExisting(level), child, hive);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=produced_bind hive={} child={} success={}", hive, child.getUUID(), ok);
            return ok;
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=produced_bind_error hive={} child={} reason={}", hive, child.getUUID(), failure.toString());
            return false;
        }
    }

    /** Removes the index only; callers must establish independently that removal is safe. */
    public static boolean forgetUnspawned(ServerLevel level, UUID hive, LivingEntity child) {
        try {
            boolean ok = HiveEconomyStore.attachExisting(level).removeEntity(child.getUUID(), hive);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=unspawned_unbind hive={} child={} success={}", hive, child.getUUID(), ok);
            return ok;
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=unspawned_unbind_error hive={} child={} reason={}", hive, child.getUUID(), failure.toString());
            return false;
        }
    }

    /** Called only for a heart physically placed by this exact member. */
    public static boolean mature(ServerLevel level, LivingEntity parent, PulsingHeartBlockEntity heart) {
        if (!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        var identity = HiveNodeIdentity.readEntity(parent.getPersistentData(), parent.getUUID());
        if (!identity.isValid() || !identity.isBound() || !heart.economicIdentityValid()
                || heart.economicHiveId() != null || heart.isRemoved() || !level.hasChunkAt(heart.getBlockPos())
                || level.getBlockEntity(heart.getBlockPos()) != heart) return false;
        try {
            var data = HiveEconomyStore.attachExisting(level);
            UUID hive = identity.hive();
            if (!validMember(data, parent, hive) || data.starterForHive(hive) == null
                    || data.block(heart.getBlockPos().asLong()) != null) return false;
            UUID instance = UUID.randomUUID();
            if (!data.bindBlock(heart.getBlockPos().asLong(), instance, hive, HiveOwnership.BlockKind.HEART)) return false;
            if (!heart.bindEconomicIdentity(hive, instance)) {
                data.removeBlock(heart.getBlockPos().asLong(), instance);
                return false;
            }
            var result = data.matureFocus(hive, heart.getBlockPos().asLong(), instance);
            if (result != HiveStarterJournal.Result.APPLIED && result != HiveStarterJournal.Result.ALREADY_APPLIED) {
                boolean removed = data.removeBlock(heart.getBlockPos().asLong(), instance);
                CarnisMod.LOGGER.info("[CarnisEconomy] event=mature_rejected parent={} heart={} reason={} unbound={}",
                        parent.getUUID(), heart.getBlockPos(), result, removed);
                return false;
            }
            CarnisMod.LOGGER.info("[CarnisEconomy] event=focus_mature hive={} parent={} heart={} instance={} available={} reserve={}",
                    hive, parent.getUUID(), heart.getBlockPos(), instance, data.available(hive), data.reserve(hive));
            return true;
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=mature_error parent={} heart={} reason={}", parent.getUUID(), heart.getBlockPos(), failure.toString());
            return false;
        }
    }
}
