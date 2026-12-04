package com.carnis.mod.block.entity;

import com.carnis.mod.block.NeuralMossBlock;
import com.carnis.mod.init.ModBlockEntities;
import com.carnis.mod.init.ModParticles;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.Connection;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.network.protocol.Packet;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

import javax.annotation.Nullable;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

public class StomachPoolBlockEntity extends BlockEntity {
    private com.carnis.mod.economy.HiveNodeIdentity economicIdentity = com.carnis.mod.economy.HiveNodeIdentity.unboundBlock();
    public boolean economicIdentityValid() { return economicIdentity.isValid(); }
    public java.util.UUID economicHiveId() { return economicIdentity.hive(); }
    public java.util.UUID economicInstanceId() { return economicIdentity.instance(); }
    public boolean bindEconomicIdentity(java.util.UUID hive, java.util.UUID instance) {
        if (!economicIdentity.bind(hive, instance)) return false;
        setChanged(); return true;
    }
    private static final int MAX_ATTRACTED = 8;
    private static final int RESERVATION_TTL_TICKS = 600;
    private static final double RESERVATION_EXPIRY_DISTANCE_SQUARED = 16.0D;
    private static final double MAX_RESERVATION_DISTANCE_SQUARED = 256.0D;

    private long activeUntil;
    private long suppressionCheckAt;
    private boolean attractionSuppressed;
    // UUID -> game time at reservation; transient, as reservations only cover loaded mobs.
    private final Map<UUID, Long> attracted = new HashMap<>();
    // Separate digestion progress, so reservation timestamps remain stable for TTL expiry.
    private final Map<UUID, Integer> insideTicks = new HashMap<>();

    public StomachPoolBlockEntity(BlockPos pos, BlockState state) {
        this(ModBlockEntities.STOMACH_POOL.get(), pos, state);
    }

    protected StomachPoolBlockEntity(net.minecraft.world.level.block.entity.BlockEntityType<? extends StomachPoolBlockEntity> type,
                                     BlockPos pos, BlockState state) {
        super(type, pos, state);
    }

    /** Размер пула бронирования; у Бездной Пасти — свой лимит. */
    protected int maxAttracted() { return MAX_ATTRACTED; }

    /** Тиков переваривания до гибели моба; у Бездной Пасти — меньше. */
    protected int digestTicks() { return 200; }

    /** Максимальная дистанция привлечения моба к бассейну². */
    protected double maxReservationDistanceSquared() { return MAX_RESERVATION_DISTANCE_SQUARED; }

    private void pruneAttracted(ServerLevel server) {
        long now = server.getGameTime();
        attracted.entrySet().removeIf(entry -> {
            UUID id = entry.getKey();
            Entity entity = server.getEntity(id);
            if (!(entity instanceof Mob mob) || !mob.isAlive() || mob.isRemoved()
                    || NeuralMossBlock.isHive(mob)) {
                insideTicks.remove(id);
                return true;
            }

            double distanceSquared = mob.distanceToSqr(
                    worldPosition.getX() + 0.5D,
                    worldPosition.getY() + 0.5D,
                    worldPosition.getZ() + 0.5D);
            boolean timedOutBeforeArrival = now - entry.getValue() > RESERVATION_TTL_TICKS
                    && distanceSquared > RESERVATION_EXPIRY_DISTANCE_SQUARED;
            boolean outOfRange = distanceSquared > maxReservationDistanceSquared();
            if (timedOutBeforeArrival || outOfRange) insideTicks.remove(id);
            return timedOutBeforeArrival || outOfRange;
        });
        insideTicks.keySet().removeIf(id -> !attracted.containsKey(id));
    }

    public boolean attractionSuppressed(ServerLevel server) {
        if (server.getGameTime() >= suppressionCheckAt) {
            attractionSuppressed = com.carnis.mod.world.HiveCommand.oldOrganSuppressed(server, worldPosition);
            suppressionCheckAt = server.getGameTime() + 20;
        }
        return attractionSuppressed;
    }

    public boolean reserve(Mob mob) {
        if (!(level instanceof ServerLevel server) || isRemoved() || !mob.isAlive() || mob.level() != level
                || NeuralMossBlock.isHive(mob)) return false;
        pruneAttracted(server);
        if (mob.distanceToSqr(worldPosition.getX() + 0.5D, worldPosition.getY() + 0.5D,
                worldPosition.getZ() + 0.5D) > maxReservationDistanceSquared()) return false;
        UUID id = mob.getUUID();
        if (attracted.containsKey(id)) return true;
        if (attracted.size() >= maxAttracted()) return false;
        attracted.put(id, server.getGameTime());
        insideTicks.put(id, 0);
        return true;
    }

    /**
     * Есть ли у моба действующее бронирование на бассейне/пасти не дальше
     * радиуса удержания резерва ({@value #MAX_RESERVATION_DISTANCE_SQUARED}²,
     * 16 блоков). Защита улья (шипастые плети) этим проверяет, что моб —
     * добыча, идущая к органу переваривания, а не враг: такая добыча плетью
     * не бьётся и не откидывается (2026-11-29).
     *
     * <p>Идёт по индексу Улья, а не по миру: аллокации минимальны, и при
     * сломанном органе (блок-сущности больше нет) проверка сама по себе
     * вырождается в false — моб снова становится обычной целью плети.
     */
    public static boolean isReservedForDigestion(net.minecraft.server.level.ServerLevel level, Mob mob) {
        var index = com.carnis.mod.world.HiveNetwork.get(level);
        for (com.carnis.mod.world.HiveNetwork.Kind kind : new com.carnis.mod.world.HiveNetwork.Kind[]{
                com.carnis.mod.world.HiveNetwork.Kind.POOL, com.carnis.mod.world.HiveNetwork.Kind.MAW}) {
            for (BlockPos p : index.positions(kind, mob.blockPosition(), 24)) {
                if (level.hasChunkAt(p) && level.getBlockEntity(p) instanceof StomachPoolBlockEntity pool && pool.hasReservation(mob)) {
                    return true;
                }
            }
        }
        return false;
    }

    /** Keep a victim already inside, or travelling to the chosen organ; release obsolete travel reservations. */
    public static boolean keepOrReleaseReservation(ServerLevel server, Mob mob, BlockPos target) {
        boolean keep = false;
        var index = com.carnis.mod.world.HiveNetwork.get(server);
        for (var kind : new com.carnis.mod.world.HiveNetwork.Kind[]{
                com.carnis.mod.world.HiveNetwork.Kind.POOL, com.carnis.mod.world.HiveNetwork.Kind.MAW}) {
            for (BlockPos pos : index.positions(kind, mob.blockPosition(), 24)) {
                if (!server.hasChunkAt(pos) || !(server.getBlockEntity(pos) instanceof StomachPoolBlockEntity pool)
                        || !pool.hasReservation(mob)) continue;
                double distance = mob.distanceToSqr(pos.getX() + .5D, pos.getY() + .5D, pos.getZ() + .5D);
                boolean inside = distance <= 1.0D && mob.getBoundingBox().intersects(new net.minecraft.world.phys.AABB(pos));
                if (inside || pos.equals(target)) keep = true;
                else pool.release(mob);
            }
        }
        return keep;
    }

    public boolean hasReservation(Mob mob) {
        return !NeuralMossBlock.isHive(mob) && attracted.containsKey(mob.getUUID());
    }

    public void release(Mob mob) {
        UUID id = mob.getUUID();
        attracted.remove(id);
        insideTicks.remove(id);
    }

    /** Вызывается целью удержания один раз за серверный тик внутри бассейна. */
    public boolean countInsideTick(Mob mob) {
        UUID id = mob.getUUID();
        if (NeuralMossBlock.isHive(mob) || !mob.isAlive() || mob.isRemoved()) {
            release(mob);
            return false;
        }
        if (!attracted.containsKey(id)) return false;

        int ticks = insideTicks.getOrDefault(id, 0) + 1;
        if (ticks >= digestTicks()) {
            release(mob);
            // Use the normal damage/death pipeline. Never forcibly discard a
            // mob whose death was blocked or cancelled by another handler.
            if (level instanceof ServerLevel server) {
                var heart = com.carnis.mod.world.DigestionSettlement.mark(server, worldPosition, mob);
                mob.hurt(mob.damageSources().generic(), Float.MAX_VALUE);
                com.carnis.mod.world.DigestionSettlement.complete(server, mob, heart,
                        this instanceof AbyssalMawBlockEntity);
            }
            return true;
        }
        insideTicks.put(id, ticks);
        return false;
    }

    public boolean isDigesting() {
        return level != null && level.getGameTime() < activeUntil;
    }

    public void markDigesting() {
        if (!(level instanceof ServerLevel server)) return;
        if (activeUntil - server.getGameTime() > 20) return;
        activeUntil = server.getGameTime() + 40;
        setChanged();
        server.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), 3);
    }

    public static void tick(Level level, BlockPos pos, BlockState state, StomachPoolBlockEntity pool) {
        if (!level.isClientSide) return;
        boolean active = pool.isDigesting();
        if (level.random.nextInt(active ? 3 : 20) != 0) return;
        double x = pos.getX() + .18 + level.random.nextDouble() * .64;
        double z = pos.getZ() + .18 + level.random.nextDouble() * .64;
        level.addParticle(active && level.random.nextBoolean()
                        ? ModParticles.BIOMASS_SPARK.get() : ParticleTypes.BUBBLE_POP,
                x, pos.getY() + .66, z, 0, .025, 0);
    }

    @Override
    protected void saveAdditional(CompoundTag tag) {
        super.saveAdditional(tag);
        tag.putLong("ActiveUntil", activeUntil);
        economicIdentity.write(tag);
    }

    @Override
    public void load(CompoundTag tag) {
        super.load(tag);
        activeUntil = tag.getLong("ActiveUntil");
        economicIdentity = com.carnis.mod.economy.HiveNodeIdentity.readBlock(tag);
    }

    @Override
    public CompoundTag getUpdateTag() {
        return saveWithoutMetadata();
    }

    @Nullable
    @Override
    public Packet<ClientGamePacketListener> getUpdatePacket() {
        return ClientboundBlockEntityDataPacket.create(this);
    }

    @Override
    public void onDataPacket(Connection connection, ClientboundBlockEntityDataPacket packet) {
        CompoundTag tag = packet.getTag();
        if (tag != null) load(tag);
    }
}
