package com.carnis.mod.economy;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.dimension.DimensionType;
import net.minecraft.world.level.storage.LevelResource;
import java.io.IOException;
import java.nio.file.Path;
import java.util.Map;
import java.util.WeakHashMap;

/**
 * Experimental per-dimension store for new worlds. A durable marker prevents
 * silently recreating a missing snapshot after initialization. Not a migration
 * mechanism; the marker and world files are not a single atomic transaction.
 */
public final class HiveEconomyStore {
    private static final String NAME = "carnis_hive_economy_v6";
    private static final Map<ServerLevel, HiveEconomyData> ATTACHED = new WeakHashMap<>();
    private HiveEconomyStore() { }

    /** Initialize once for a new world; never recreate while the marker exists. */
    public static HiveEconomyData openOrInitializeNewWorld(ServerLevel level) throws IOException {
        if (!level.getServer().isSameThread()) throw new IllegalStateException("Economy access outside server thread");
        if (ATTACHED.containsKey(level)) return ATTACHED.get(level);
        Path root = level.getServer().getWorldPath(LevelResource.ROOT);
        Path dir = DimensionType.getStorageFolder(level.dimension(), root).resolve("data");
        java.nio.file.Files.createDirectories(dir);
        Path file = dir.resolve(NAME + ".dat");
        Path marker = dir.resolve(NAME + ".initialized");
        if (java.nio.file.Files.exists(marker, java.nio.file.LinkOption.NOFOLLOW_LINKS)) {
            if (!java.nio.file.Files.isRegularFile(marker, java.nio.file.LinkOption.NOFOLLOW_LINKS))
                throw new IOException("Invalid economy initialization marker: " + marker);
            return attachExisting(level); // missing/corrupt file fails closed
        }
        try {
            java.nio.file.Files.createFile(marker);
        } catch (java.nio.file.FileAlreadyExistsException concurrent) {
            return attachExisting(level);
        }
        // Marker before first publication: a crash here may require manual repair,
        // but will not silently create a second economy on restart.
        try (var f = java.nio.channels.FileChannel.open(marker, java.nio.file.StandardOpenOption.WRITE)) { f.force(true); }
        try (var d = java.nio.channels.FileChannel.open(dir, java.nio.file.StandardOpenOption.READ)) { d.force(true); }
        HiveEconomyData data;
        try { data = HiveEconomyData.bootstrapNew(file, HiveEconomyData.emptyImage()); }
        catch (java.nio.file.FileAlreadyExistsException exists) { return attachExisting(level); }
        level.getDataStorage().set(NAME, data);
        ATTACHED.put(level, data);
        return data;
    }

    /** A missing marker AND snapshot mean no seed claim has ever been published here.
     * Any partial initialization or unreadable state is an error, not an empty ledger. */
    public static HiveEconomyData attachIfInitialized(ServerLevel level) throws IOException {
        if (!level.getServer().isSameThread()) throw new IllegalStateException("Economy access outside server thread");
        HiveEconomyData cached = ATTACHED.get(level);
        if (cached != null) return cached;
        Path root = level.getServer().getWorldPath(LevelResource.ROOT);
        Path dir = DimensionType.getStorageFolder(level.dimension(), root).resolve("data");
        var nofollow = java.nio.file.LinkOption.NOFOLLOW_LINKS;
        if (java.nio.file.Files.notExists(dir.resolve(NAME + ".dat"), nofollow)
                && java.nio.file.Files.notExists(dir.resolve(NAME + ".initialized"), nofollow)) return null;
        return attachExisting(level);
    }

    public static HiveEconomyData attachExisting(ServerLevel level) throws IOException {
        if (!level.getServer().isSameThread()) throw new IllegalStateException("Economy access outside server thread");
        HiveEconomyData cached = ATTACHED.get(level);
        if (cached != null) return cached;
        Path root = level.getServer().getWorldPath(LevelResource.ROOT);
        Path path = DimensionType.getStorageFolder(level.dimension(), root).resolve("data").resolve(NAME + ".dat");
        HiveEconomyData data = HiveEconomyData.openExisting(path);
        for (var entry : data.promotionEntries()) {
            if (entry.state() == HivePromotionJournal.State.PREPARED)
                com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=promotion_recovery_required dimension={} hive={} tx={} parent={} first={} second={} nexus={} held={} reason=world_and_ledger_not_atomic",
                        level.dimension(), entry.plan().hive(), entry.plan().tx(), net.minecraft.core.BlockPos.of(entry.plan().parentPosition()),
                        net.minecraft.core.BlockPos.of(entry.plan().firstPosition()), net.minecraft.core.BlockPos.of(entry.plan().secondPosition()), entry.plan().nexus(), entry.plan().cost());
        }
        for (var entry : data.spendEntries()) {
            if (entry.state() == HiveSpendJournal.State.HELD)
                com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=spend_recovery_required dimension={} hive={} tx={} action={} held={} target={} instance={} source={} source_instance={} reason=world_and_ledger_not_atomic",
                        level.dimension(), entry.plan().hive(), entry.plan().transaction(), entry.plan().action(), entry.plan().cost(),
                        entry.plan().targetPosition() == null ? null : net.minecraft.core.BlockPos.of(entry.plan().targetPosition()), entry.plan().targetInstance(),
                        entry.plan().sourcePosition() == null ? null : net.minecraft.core.BlockPos.of(entry.plan().sourcePosition()), entry.plan().sourceInstance());
        }
        // Register only the successfully read, validated and path-bound object.
        // This name is private to this store; no other caller may use computeIfAbsent.
        level.getDataStorage().set(NAME, data);
        ATTACHED.put(level, data);
        return data;
    }
}
