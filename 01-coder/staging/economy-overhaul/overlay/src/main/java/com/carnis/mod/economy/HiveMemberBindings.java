package com.carnis.mod.economy;

import com.carnis.mod.entity.HivemindLinkedMob;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import java.util.Objects;
import java.util.UUID;

/**
 * Explicit loaded-member binding only. The caller must prove ancestry or other
 * authoritative ownership; proximity is never sufficient. The member NBT and
 * ledger are separate saves, so this is not an atomic migration protocol.
 */
public final class HiveMemberBindings {
    public enum Result { BOUND, UNAVAILABLE, INVALID_IDENTITY, UNKNOWN_HIVE, CONFLICT, SOURCE_UNTRUSTED }
    private HiveMemberBindings() { }
    /** Caller must additionally prove the child's lineage; proximity is not proof. */
    public static Result inheritFromMember(ServerLevel level, UUID parentId, UUID childId, HiveEconomyData data) {
        Objects.requireNonNull(level); Objects.requireNonNull(parentId); Objects.requireNonNull(childId); Objects.requireNonNull(data);
        if (!level.getServer().isSameThread()) throw new IllegalStateException("member binding outside server thread");
        if (parentId.equals(childId)) return Result.SOURCE_UNTRUSTED;
        var entity = level.getEntity(parentId);
        if (!(entity instanceof Mob parent) || !(parent instanceof HivemindLinkedMob)
                || !parent.isAlive() || parent.isRemoved() || !parentId.equals(parent.getUUID())) return Result.SOURCE_UNTRUSTED;
        var identity = HiveNodeIdentity.readEntity(parent.getPersistentData(), parentId);
        var recorded = data.entity(parentId);
        if (!identity.isValid() || !identity.isBound() || recorded == null
                || recorded.kind() != HiveOwnership.EntityKind.MEMBER || !recorded.hive().equals(identity.hive()))
            return Result.SOURCE_UNTRUSTED;
        return bindLoaded(level, childId, identity.hive(), data);
    }
    public static Result bindLoaded(ServerLevel level, UUID memberId, UUID hive, HiveEconomyData data) {
        Objects.requireNonNull(level); Objects.requireNonNull(memberId); Objects.requireNonNull(hive); Objects.requireNonNull(data);
        if (!level.getServer().isSameThread()) throw new IllegalStateException("member binding outside server thread");
        var entity = level.getEntity(memberId);
        if (!(entity instanceof Mob mob) || !(mob instanceof HivemindLinkedMob)
                || !mob.isAlive() || mob.isRemoved() || !memberId.equals(mob.getUUID())) return Result.UNAVAILABLE;
        if (!data.hasHive(hive)) return Result.UNKNOWN_HIVE;
        var identity = HiveNodeIdentity.readEntity(mob.getPersistentData(), memberId);
        if (!identity.isValid()) return Result.INVALID_IDENTITY;
        if (identity.hive() != null && !identity.hive().equals(hive)) return Result.CONFLICT;
        var registered = data.entity(memberId);
        if (registered != null && (!registered.hive().equals(hive) || registered.kind() != HiveOwnership.EntityKind.MEMBER))
            return Result.CONFLICT;
        if (!data.bindEntity(memberId, hive, HiveOwnership.EntityKind.MEMBER)) return Result.CONFLICT;
        if (!identity.bind(hive, memberId)) throw new IllegalStateException("member identity changed during binding");
        identity.write(mob.getPersistentData());
        return Result.BOUND;
    }
}
