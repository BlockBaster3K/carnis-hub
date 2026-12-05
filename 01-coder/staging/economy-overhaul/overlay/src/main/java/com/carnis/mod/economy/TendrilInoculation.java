package com.carnis.mod.economy;

import com.carnis.mod.CarnisMod;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import java.util.UUID;
import java.util.function.BooleanSupplier;

/** Fence an inoculation whose ownership handoff is not atomic with entity/world saves. */
public final class TendrilInoculation {
    private static final String UNRESOLVED = "carnis:economy_unresolved_inoculation";
    private TendrilInoculation() { }
    public static boolean unresolved(LivingEntity host) { return host.getPersistentData().getBoolean(UNRESOLVED); }
    private static boolean live(ServerLevel level, LivingEntity entity, UUID id) {
        return entity != null && entity.isAlive() && !entity.isRemoved() && entity.level() == level
                && id.equals(entity.getUUID()) && level.getEntity(id) == entity;
    }
    /** Called only after the attack chance succeeds. The supplied begin callback is the existing infection action. */
    public static boolean begin(ServerLevel level, LivingEntity tendril, LivingEntity host,
                                Runnable begin, BooleanSupplier infected) {
        if (level == null || tendril == null || host == null || begin == null || infected == null) return false;
        if (!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        UUID sourceId = tendril.getUUID(), hostId = host.getUUID();
        if (sourceId.equals(hostId) || !live(level, tendril, sourceId) || !live(level, host, hostId))
            return rejected(sourceId, hostId, "entity_unavailable");
        if (!LegacyMemberFence.allowed(level, host)) return rejected(sourceId, hostId, "host_identity");
        var identity = HiveNodeIdentity.readEntity(tendril.getPersistentData(), sourceId);
        if (!identity.isValid() || unresolved(tendril)) return rejected(sourceId, hostId, "source_identity");
        UUID hive = identity.hive();
        UUID seed = !identity.isBound() && tendril.getPersistentData().hasUUID(HiveFocusGame.NATURAL_SOURCE)
                ? tendril.getPersistentData().getUUID(HiveFocusGame.NATURAL_SOURCE) : null;
        if (identity.isBound() ? !hive.equals(HiveFocusGame.memberHive(level, tendril))
                : !LegacyMemberFence.allowed(level, tendril)) return rejected(sourceId, hostId, "source_owner_unconfirmed");
        if (seed != null) {
            String area = NaturalSeedArea.check(level, host.blockPosition(), seed);
            if (!"ok".equals(area)) return rejected(sourceId, hostId, "natural_area_" + area);
        }
        // Set before effects/callbacks. If any part is ambiguous, never downgrade this host to legacy.
        host.getPersistentData().putBoolean(UNRESOLVED, true);
        try {
            begin.run();
            if (!infected.getAsBoolean() || !live(level, host, hostId) || !live(level, tendril, sourceId))
                return uncertain(sourceId, hostId, "infection_or_entity_changed");
            boolean bound;
            if (identity.isBound()) {
                bound = hive.equals(HiveFocusGame.memberHive(level, tendril))
                        && HiveFocusGame.inherit(level, tendril, host)
                        && hive.equals(HiveFocusGame.memberHive(level, host));
            } else if (seed != null) {
                bound = tendril.getPersistentData().hasUUID(HiveFocusGame.NATURAL_SOURCE)
                        && seed.equals(tendril.getPersistentData().getUUID(HiveFocusGame.NATURAL_SOURCE))
                        && LegacyMemberFence.allowed(level, tendril)
                        && HiveFocusGame.infect(level, seed, host, host.blockPosition())
                        && HiveFocusGame.memberHive(level, host) != null;
            } else {
                // The host has the temporary marker; inspect its identity and index directly.
                var hostIdentity = HiveNodeIdentity.readEntity(host.getPersistentData(), hostId);
                var data = HiveEconomyStore.attachIfInitialized(level);
                bound = LegacyMemberFence.allowed(level, tendril) && hostIdentity.isValid() && !hostIdentity.isBound()
                        && (data == null || !data.isWriteFailed() && data.entity(hostId) == null
                            && !data.hasConsumedBulbBuilder(hostId));
            }
            if (!bound || !live(level, host, hostId) || !live(level, tendril, sourceId))
                return uncertain(sourceId, hostId, "ownership_unconfirmed");
            host.getPersistentData().remove(UNRESOLVED);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=inoculation_route source={} host={} route={} natural_source={} world_save_atomic=false",
                    sourceId, hostId, identity.isBound() ? "bound" : seed != null ? "natural" : "unbound", seed);
            return true;
        } catch (java.io.IOException | RuntimeException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=inoculation_uncertain source={} host={} reason={} world_save_atomic=false", sourceId, hostId, failure.toString());
            return false;
        }
    }
    private static boolean rejected(UUID source, UUID host, String reason) {
        CarnisMod.LOGGER.info("[CarnisEconomy] event=inoculation_rejected source={} host={} reason={}", source, host, reason);
        return false;
    }
    private static boolean uncertain(UUID source, UUID host, String reason) {
        CarnisMod.LOGGER.info("[CarnisEconomy] event=inoculation_uncertain source={} host={} reason={} world_save_atomic=false", source, host, reason);
        return false;
    }
}
