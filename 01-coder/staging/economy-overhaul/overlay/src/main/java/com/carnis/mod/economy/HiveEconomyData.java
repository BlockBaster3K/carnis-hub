package com.carnis.mod.economy;

import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtIo;
import net.minecraft.nbt.NbtAccounter;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.nbt.Tag;
import net.minecraft.world.level.saveddata.SavedData;

import java.io.File;
import java.io.BufferedInputStream;
import java.io.DataInputStream;
import java.util.zip.GZIPInputStream;
import java.io.IOException;
import java.nio.channels.FileChannel;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.nio.file.StandardOpenOption;
import java.nio.file.attribute.BasicFileAttributes;
import java.util.Collection;
import java.util.HashSet;
import java.util.Set;
import java.util.UUID;

/**
 * Experimental per-dimension snapshot. The store opens it directly, never via
 * computeIfAbsent (which treats a read error as missing). The snapshot and
 * Minecraft world files are not an atomic transaction. Server thread only.
 */
public final class HiveEconomyData extends SavedData {
    private static final int VERSION = 6;
    // Explicit safety ceilings. Oversize snapshots require offline inspection,
    // never deletion or automatic reinitialization.
    static final long MAX_COMPRESSED_BYTES = 64L * 1024 * 1024;
    static final long MAX_DECOMPRESSED_BYTES = 128L * 1024 * 1024;
    static final long MAX_NBT_MEMORY_BYTES = 128L * 1024 * 1024;
    private HiveOwnershipData ownership = new HiveOwnershipData();
    private HiveTreasuryData treasury = new HiveTreasuryData();
    private LegacyFundEscrow migration = new LegacyFundEscrow();
    private PreyRegistry prey = new PreyRegistry();
    private HivePromotionJournal promotions = new HivePromotionJournal();
    private HiveSpendJournal spends = new HiveSpendJournal();
    private HiveStarterJournal starters = new HiveStarterJournal();
    private Path openedPath;
    private boolean writeFailed;
    private boolean bootstrapConsumed;

    /** Makes an unbound empty image for controlled initialization/testing only. */
    public static HiveEconomyData emptyImage() { return new HiveEconomyData(); }

    /**
     * Explicitly create a new snapshot without overwriting anything. The caller
     * must explicitly authorize bootstrap for the dimension. An atomic hard link
     * publishes a completely written same-directory
     * temp file; unsupported filesystems fail closed. If fsync fails after the
     * link, the destination may exist and must be inspected, never replaced.
     * The operator-only debug command invokes this for a new test world.
     */
    public static HiveEconomyData bootstrapNew(Path path, HiveEconomyData image) throws IOException {
        if (image == null || image.openedPath != null) throw new IllegalArgumentException("image must be unbound");
        image.requireWritable();
        Path target = path.toAbsolutePath().normalize();
        Path temp = null;
        try {
            CompoundTag disk = new CompoundTag(); disk.put("data", image.save(new CompoundTag()));
            NbtUtils.addCurrentDataVersion(disk);
            temp = Files.createTempFile(target.getParent(), ".carnis-economy-bootstrap-", ".tmp");
            NbtIo.writeCompressed(disk, temp.toFile());
            // Refuse to publish a snapshot the bounded loader cannot reopen.
            openExisting(temp);
            try (FileChannel file = FileChannel.open(temp, StandardOpenOption.WRITE)) { file.force(true); }
            // From the instant publication is attempted the seed must never be
            // used again: even an exception may leave a published destination.
            image.bootstrapConsumed = true;
            Files.createLink(target, temp); // CREATE_NEW semantics, no overwrite of existing file/symlink.
            Files.delete(temp); temp = null;
            DirectorySync.sync(target.getParent());
            return openExisting(target);
        } finally {
            if (temp != null) try { Files.deleteIfExists(temp); } catch (IOException ignored) { }
        }
    }
    /** Fail closed for missing, unreadable, malformed, or non-regular files. */
    public static HiveEconomyData openExisting(Path path) throws IOException {
        Path absolute = path.toAbsolutePath().normalize();
        requireRegularFile(absolute);
        if (Files.size(absolute) > MAX_COMPRESSED_BYTES) throw new IOException("Economy file exceeds compressed size limit");
        CompoundTag disk;
        // NbtIo.readCompressed uses an unlimited accounter in 1.20.1.
        // Use both a bounded expanded stream and a bounded allocation account.
        try (var file = Files.newInputStream(absolute, StandardOpenOption.READ, LinkOption.NOFOLLOW_LINKS);
             var gzip = new GZIPInputStream(new BufferedInputStream(file));
             var input = new DataInputStream(new BoundedInputStream(gzip, MAX_DECOMPRESSED_BYTES))) {
            disk = NbtIo.read(input, new NbtAccounter(MAX_NBT_MEMORY_BYTES));
            // Consume the gzip trailer (including CRC) and reject trailing data.
            if (input.read() != -1) throw new IOException("Trailing economy NBT data");
        } catch (RuntimeException invalid) { throw new IOException("Cannot read economy file", invalid); }
        if (disk == null || !disk.contains("data", Tag.TAG_COMPOUND)) throw new IOException("Missing economy data root");
        HiveEconomyData data;
        try { data = parse(disk.getCompound("data")); }
        catch (RuntimeException invalid) { throw new IOException("Invalid economy data", invalid); }
        data.openedPath = absolute;
        return data;
    }
    private static HiveEconomyData parse(CompoundTag root) {
        if (!root.contains("Version", Tag.TAG_INT) || root.getInt("Version") != VERSION
                || !root.contains("Ownership", Tag.TAG_COMPOUND) || !root.contains("Treasury", Tag.TAG_COMPOUND)
                || !root.contains("Migration", Tag.TAG_COMPOUND))
            throw new IllegalArgumentException("Invalid economy snapshot");
        HiveEconomyData result = new HiveEconomyData();
        result.ownership = HiveOwnershipData.load(root.getCompound("Ownership"));
        result.treasury = HiveTreasuryData.load(root.getCompound("Treasury"));
        if (!result.ownership.isHealthy() || !result.treasury.isHealthy())
            throw new IllegalArgumentException("Invalid ownership or treasury");
        Set<UUID> owners = new HashSet<>(result.ownership.snapshot().hives());
        Set<UUID> accounts = new HashSet<>();
        for (var a : result.treasury.snapshot().accounts()) accounts.add(a.hive());
        if (!owners.equals(accounts)) throw new IllegalArgumentException("Hive/account mismatch");
        result.migration = LegacyFundEscrowNbt.load(root.getCompound("Migration"), result.treasury.ledgerForAggregate());
        result.prey = PreyRegistryNbt.load(root, result.treasury.ledgerForAggregate());
        result.promotions = HivePromotionJournalNbt.load(root, result.ownership.registryForAggregate(), result.treasury.ledgerForAggregate());
        result.spends = HiveSpendJournalNbt.load(root, result.treasury.ledgerForAggregate());
        result.starters = HiveStarterJournalNbt.load(root, result.ownership.registryForAggregate(), result.treasury.ledgerForAggregate());
        for (var entry : result.spends.snapshot()) {
            if (result.promotions.contains(entry.plan().transaction())) throw new IllegalArgumentException("duplicate transaction across journals");
            var plan = entry.plan();
            if (entry.state() == HiveSpendJournal.State.HELD && plan.targetPosition() != null)
                for (long position : HiveSpendJournal.positions(plan))
                    if (result.promotions.claimsBlock(position, plan.targetInstance()))
                        throw new IllegalArgumentException("overlapping promotion and spend target");
            if (entry.state() == HiveSpendJournal.State.HELD && plan.sourcePosition() != null
                    && result.promotions.claimsBlock(plan.sourcePosition(), plan.sourceInstance()))
                throw new IllegalArgumentException("overlapping promotion and spend source");
        }
        return result;
    }
    @Override public CompoundTag save(CompoundTag root) {
        root.putInt("Version", VERSION);
        root.put("Ownership", ownership.save(new CompoundTag()));
        root.put("Treasury", treasury.save(new CompoundTag()));
        root.put("Migration", LegacyFundEscrowNbt.save(migration));
        root.put("PreyReceipts", PreyRegistryNbt.save(prey));
        root.put("Promotions", HivePromotionJournalNbt.save(promotions));
        root.put("Spends", HiveSpendJournalNbt.save(spends));
        root.put("Starters", HiveStarterJournalNbt.save(starters));
        return root;
    }
    /**
     * SavedData's stock writer truncates the destination and clears dirty even on
     * IO failure. This draft writes and fsyncs a same-directory temp file and
     * requires atomic replacement. It refuses an unbound/missing destination.
     * Filesystem and real-server failure semantics still require integration tests.
     */
    @Override public void save(File destination) {
        requireWritable();
        if (!isDirty()) return;
        writeSnapshot(destination.toPath());
    }
    /** True only for this in-memory instance; it is not a filesystem health check. */
    public boolean isWriteFailed() { return writeFailed; }
    public boolean isBootstrapConsumed() { return bootstrapConsumed; }
    private void requireWritable() {
        if (bootstrapConsumed) throw new IllegalStateException("Bootstrap seed consumed; inspect or use the published image");
        if (writeFailed) throw new IllegalStateException("Economy write failed; isolate this instance and inspect disk before recovery");
    }
    private void writeSnapshot(Path destination) {
        requireWritable();
        Path target = destination.toAbsolutePath().normalize();
        if (openedPath == null || !openedPath.equals(target)) throw new IllegalStateException("Unbound economy file");
        Path temp = null;
        try {
            requireRegularFile(target);
            CompoundTag disk = new CompoundTag(); disk.put("data", save(new CompoundTag()));
            NbtUtils.addCurrentDataVersion(disk);
            temp = Files.createTempFile(target.getParent(), ".carnis-economy-", ".tmp");
            NbtIo.writeCompressed(disk, temp.toFile());
            // Refuse to publish a snapshot the bounded loader cannot reopen.
            openExisting(temp);
            try (FileChannel file = FileChannel.open(temp, StandardOpenOption.WRITE)) { file.force(true); }
            requireRegularFile(target);
            Files.move(temp, target, StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
            temp = null;
            // DirectorySync warns and tolerates only the known Windows directory-open
            // denial; other failures quarantine this writer, including force/close.
            DirectorySync.sync(target.getParent());
            setDirty(false);
        } catch (IOException | RuntimeException failure) {
            // A replacement may already have succeeded when directory sync failed.
            // Never retry this in-memory state blindly: disk must be inspected.
            writeFailed = true;
            setDirty();
            throw new IllegalStateException("Economy save failed; durable state is uncertain", failure);
        } finally {
            if (temp != null) try { Files.deleteIfExists(temp); } catch (IOException ignored) { }
        }
    }
    private static void requireRegularFile(Path path) throws IOException {
        BasicFileAttributes attrs = Files.readAttributes(path, BasicFileAttributes.class, LinkOption.NOFOLLOW_LINKS);
        if (!attrs.isRegularFile()) throw new IOException("Economy path is not a regular file: " + path);
    }
    public boolean createHive(UUID hive, long reserve) { requireWritable();
        if (ownership.hasHive(hive) || treasury.contains(hive)) return false;
        if (reserve < 0) throw new IllegalArgumentException("negative reserve");
        if (!ownership.createHive(hive) || !treasury.create(hive, 0, reserve)) throw new IllegalStateException("hive creation conflict");
        setDirty(); return true;
    }
    /** Caller must prove a unique eligible origin; this method is not registered to world events. */
    public HiveStarterJournal.Result startFocus(HiveStarterJournal.Plan plan) {
        requireWritable(); java.util.Objects.requireNonNull(plan);
        var prior = starters.source(plan.source());
        if (prior != null) return prior.plan().equals(plan) ? HiveStarterJournal.Result.ALREADY_APPLIED : HiveStarterJournal.Result.CONFLICT;
        var owners = ownership.registryForAggregate(); var ledger = treasury.ledgerForAggregate();
        if (promotions.claimsBlock(plan.position(), plan.anchor()) || !starters.canStart(plan, owners, ledger))
            return HiveStarterJournal.Result.CONFLICT;
        if (!owners.createHive(plan.hive()) || !ledger.create(plan.hive(), HiveStarterJournal.INITIAL_GRANT, 0)
                || !owners.bindBlock(plan.position(), plan.anchor(), plan.hive(), HiveOwnership.BlockKind.FOCUS))
            throw new IllegalStateException("starter preflight failed during mutation");
        starters.recordStarted(plan); setDirty(); return HiveStarterJournal.Result.APPLIED;
    }
    /** File barrier only, not proof that the source or anchor was saved by Minecraft. */
    public HiveStarterJournal.Result startFocusDurably(HiveStarterJournal.Plan plan) {
        requireWritable();
        if (openedPath == null) throw new IllegalStateException("Cannot publish on an unbound snapshot");
        var result = startFocus(plan);
        if (result == HiveStarterJournal.Result.APPLIED || result == HiveStarterJournal.Result.ALREADY_APPLIED)
            writeSnapshot(openedPath);
        return result;
    }
    public HiveStarterJournal.Entry starter(UUID source) { return starters.source(source); }
    public HiveStarterJournal.Entry starterForHive(UUID hive) { return starters.hive(hive); }
    public java.util.List<HiveStarterJournal.Entry> starterEntries() { return starters.snapshot(); }
    /** Caller must verify that the registered heart really exists before maturing. */
    public HiveStarterJournal.Result matureFocus(UUID hive, long heartPos, UUID instance) {
        requireWritable();
        var r = starters.mature(hive, heartPos, instance, ownership.registryForAggregate(), treasury.ledgerForAggregate());
        if (r == HiveStarterJournal.Result.APPLIED) setDirty(); return r;
    }
    /** Claim before effects: a crash can lose the star but never replays it automatically. */
    public boolean claimManualStarDurably(UUID hive, long pos, UUID instance) {
        requireWritable();
        if (!starters.claimManualStar(hive, pos, instance)) return false;
        setDirty(); flushDurably(); return true;
    }
    public boolean hasHive(UUID hive) { return ownership.hasHive(hive); }
    public long available(UUID hive) { return treasury.available(hive); }
    public long held(UUID hive) { return treasury.held(hive); }
    public long reserve(UUID hive) { return treasury.reserve(hive); }
    public boolean credit(UUID hive, long amount) { requireWritable(); if (promotions.hasPendingForHive(hive)) return false; boolean ok = treasury.credit(hive, amount); if (ok) setDirty(); return ok; }
    public TreasuryLedger.ImportResult importOnce(String source, UUID hive, long amount) { requireWritable();
        if (source != null && source.startsWith(LegacyFundEscrow.RECEIPT_PREFIX))
            throw new IllegalArgumentException("reserved migration source namespace");
        var r = treasury.importOnce(source, hive, amount); if (r == TreasuryLedger.ImportResult.APPLIED) setDirty(); return r;
    }
    /** Only after the legacy dimension fund has been frozen externally. */
    public LegacyFundEscrow.CaptureResult captureLegacyFund(String source, long amount) { requireWritable();
        var r = migration.capture(source, amount); if (r == LegacyFundEscrow.CaptureResult.CAPTURED) setDirty(); return r;
    }
    public LegacyFundEscrow.AllocationResult allocateLegacyFund(String id, UUID hive, long amount) { requireWritable();
        var r = migration.allocate(treasury.ledgerForAggregate(), id, hive, amount);
        if (r == LegacyFundEscrow.AllocationResult.APPLIED) setDirty(); return r;
    }
    public LegacyFundEscrow.Snapshot migrationSnapshot() { return migration.snapshot(); }
    public boolean awardPreyKill(UUID preyId, UUID hive, PreyYieldPolicy.Size size) { requireWritable();
        if (promotions.hasPendingForHive(hive)) return false;
        boolean ok = prey.awardKill(treasury.ledgerForAggregate(), preyId, hive, size); if (ok) setDirty(); return ok;
    }
    public boolean consumePrey(UUID preyId, UUID hive, PreyYieldPolicy.Size size, PreyYieldPolicy.Method method) { requireWritable();
        if (promotions.hasPendingForHive(hive)) return false;
        boolean ok = prey.consume(treasury.ledgerForAggregate(), preyId, hive, size, method); if (ok) setDirty(); return ok;
    }
    /** Persist a successful kill advance and its receipt before reporting success.
     * File and entity/world saves remain independent; an exception is ambiguous. */
    public boolean awardPreyKillDurably(UUID preyId, UUID hive, PreyYieldPolicy.Size size) {
        requireWritable();
        if (openedPath == null) throw new IllegalStateException("Cannot settle prey on an unbound snapshot");
        boolean accepted = awardPreyKill(preyId, hive, size);
        if (accepted) flushDurably();
        return accepted;
    }
    /** Persist finalized receipt and credit together before caller grants progress. */
    public boolean consumePreyDurably(UUID preyId, UUID hive, PreyYieldPolicy.Size size, PreyYieldPolicy.Method method) {
        requireWritable();
        if (openedPath == null) throw new IllegalStateException("Cannot settle prey on an unbound snapshot");
        boolean accepted = consumePrey(preyId, hive, size, method);
        if (accepted) flushDurably();
        return accepted;
    }
    public PreyReceipt.Snapshot preyReceipt(UUID preyId) { return prey.get(preyId); }
    public HivePromotionJournal.Entry promotion(UUID tx) { return promotions.get(tx); }
    public java.util.List<HivePromotionJournal.Entry> promotionEntries() { return promotions.snapshot(); }
    public boolean hasPendingPromotion(UUID hive) { return promotions.hasPendingForHive(hive); }
    /** Persist current ledger state only; not a barrier for chunks or entities. */
    public void flushDurably() {
        requireWritable();
        if (openedPath == null) throw new IllegalStateException("Cannot flush an unbound snapshot");
        writeSnapshot(openedPath);
    }
    public HivePromotionJournal.Result beginPromotion(HivePromotionJournal.Plan plan) { requireWritable();
        if (spends.contains(plan.tx()) || spends.claimsTarget(plan.parentPosition())
                || spends.claimsTarget(plan.firstPosition()) || spends.claimsTarget(plan.secondPosition()))
            return HivePromotionJournal.Result.CONFLICT;
        // Do not start while any earlier action has an unresolved hold for this hive.
        // Idempotent retries of the same prepared operation remain possible.
        if (promotions.get(plan.tx()) == null && (treasury.held(plan.hive()) != 0 || spends.hasAnyHeld(plan.hive())))
            return HivePromotionJournal.Result.CONFLICT;
        var r = promotions.begin(plan, ownership.registryForAggregate(), treasury.ledgerForAggregate());
        if (r == HivePromotionJournal.Result.APPLIED) setDirty(); return r;
    }
    /**
     * Prepare and synchronously publish the whole snapshot before any world
     * mutation. The caller must own the server thread and exclusively own this
     * path. A successful return is a filesystem barrier, not a world save.
     * On failure this object is quarantined even if a rename may have succeeded.
     * A caller must not act on an exception or an ordinary beginPromotion result.
     */
    public HivePromotionJournal.Result preparePromotionDurably(HivePromotionJournal.Plan plan) {
        requireWritable();
        if (openedPath == null) throw new IllegalStateException("Cannot prepare on an unbound snapshot");
        var result = beginPromotion(plan);
        if (result == HivePromotionJournal.Result.APPLIED || result == HivePromotionJournal.Result.ALREADY_APPLIED)
            writeSnapshot(openedPath); // force a write, even when dirty was externally cleared
        return result;
    }
    public HivePromotionJournal.Result finishPromotion(UUID tx, HivePromotionJournal.Evidence evidence) { requireWritable();
        var r = promotions.finish(tx, evidence, ownership.registryForAggregate(), treasury.ledgerForAggregate());
        if (r == HivePromotionJournal.Result.APPLIED) setDirty(); return r;
    }
    public HivePromotionJournal.Result abortPromotion(UUID tx, HivePromotionJournal.Evidence evidence) { requireWritable();
        var r = promotions.abort(tx, evidence, treasury.ledgerForAggregate());
        if (r == HivePromotionJournal.Result.APPLIED) setDirty(); return r;
    }
    public HiveSpendJournal.Entry spend(UUID tx) { return spends.get(tx); }
    public boolean claimsSpendPosition(long pos) { return spends.claimsTarget(pos); }
    public boolean claimsSpendPositionExcept(long pos, UUID tx) { return spends.claimsTargetExcept(pos, tx); }
    public boolean hasPendingAbsorption(UUID hive) { return spends.hasHeldAbsorption(hive); }
    public boolean hasPendingReinfection(UUID hive) { return spends.hasHeldReinfection(hive); }
    public boolean claimsPromotionPosition(long pos) { return promotions.claimsPosition(pos); }
    public boolean claimsPromotionBlock(long pos, UUID instance) { return promotions.claimsBlock(pos, instance); }
    public boolean claimsSeedPosition(long pos) { return spends.claimsSeedPosition(pos); }
    public boolean hasPendingVeinGrowth(UUID hive) { return spends.hasHeldVeinGrowth(hive); }
    public boolean claimsVeinPosition(long pos) { return spends.claimsVeinPosition(pos); }
    public boolean hasPendingSpend(UUID hive, HiveSpendJournal.Action action) { return spends.hasHeldFor(hive, action); }
    public java.util.List<HiveSpendJournal.Entry> spendEntries() { return spends.snapshot(); }
    public HiveSpendJournal.Entry uniqueRibInstance(UUID instance) { return spends.uniqueRibInstance(instance); }
    public boolean hasIndexedRibAt(long position) { return spends.hasIndexedRibAt(position,ownership::block); }
    public boolean hasConsumedBulbBuilder(UUID member) { return spends.hasConsumedBulbBuilder(member); }
    public boolean hasConsumedBulb(UUID instance) { return spends.hasConsumedBulb(instance); }
    /** Read-only scheduling hint for a fresh, fixed-price spatial action. Not a reservation;
     * prepareSpendDurably must still be called immediately before the mutation. */
    public boolean mayPrepareSpend(UUID hive, HiveSpendJournal.Action action, long position, UUID instance) {
        if (hive == null || action == null || instance == null || isWriteFailed() || !hasHive(hive)
                || hasPendingPromotion(hive)) return false;
        long amount = action.price(), funds = available(hive);
        if (funds < amount || amount > 0 && action.priority() == TreasuryLedger.Priority.GROWTH && funds - amount < reserve(hive)) return false;
        var plan = HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(), hive, action, position, instance);
        return mayPrepareSpend(plan);
    }
    /** Same hint for plans that reserve an explicit source as well as a target. */
    public boolean mayPrepareSpend(HiveSpendJournal.Plan plan) {
        if (plan == null || isWriteFailed() || !hasHive(plan.hive()) || hasPendingPromotion(plan.hive())) return false;
        long funds = available(plan.hive());
        if (funds < plan.cost() || plan.cost() > 0 && plan.action().priority() == TreasuryLedger.Priority.GROWTH && funds - plan.cost() < reserve(plan.hive())) return false;
        for (long cell : HiveSpendJournal.positions(plan))
            if (spends.claimsTarget(cell) || promotions.claimsBlock(cell, plan.targetInstance())) return false;
        return plan.sourceInstance() == null || !promotions.claimsBlock(plan.sourcePosition(), plan.sourceInstance());
    }
    public HiveSpendJournal.Result beginSpend(HiveSpendJournal.Plan plan) {
        requireWritable();
        if (promotions.contains(plan.transaction()) || promotions.hasPendingForHive(plan.hive()))
            return HiveSpendJournal.Result.CONFLICT;
        if (plan.targetPosition() != null)
            for (long position : HiveSpendJournal.positions(plan))
                if (promotions.claimsBlock(position, plan.targetInstance())) return HiveSpendJournal.Result.CONFLICT;
        if (plan.sourcePosition() != null && promotions.claimsBlock(plan.sourcePosition(), plan.sourceInstance()))
            return HiveSpendJournal.Result.CONFLICT;
        var r = spends.begin(plan, treasury.ledgerForAggregate());
        if (r == HiveSpendJournal.Result.APPLIED) setDirty(); return r;
    }
    /** Synchronously persist the hold before attempting a world action. */
    public HiveSpendJournal.Result prepareSpendDurably(HiveSpendJournal.Plan plan) {
        requireWritable();
        if (openedPath == null) throw new IllegalStateException("Cannot prepare on an unbound snapshot");
        var r = beginSpend(plan);
        if (r == HiveSpendJournal.Result.APPLIED || r == HiveSpendJournal.Result.ALREADY_APPLIED) writeSnapshot(openedPath);
        return r;
    }
    public HiveSpendJournal.Result settleSpend(UUID tx, HiveSpendJournal.Evidence evidence) {
        requireWritable();
        var r = spends.settle(tx, evidence, treasury.ledgerForAggregate());
        if (r == HiveSpendJournal.Result.APPLIED) setDirty(); return r;
    }
    public boolean tryReserve(UUID hive, UUID tx, long amount, TreasuryLedger.Priority priority) { requireWritable();
        if (promotions.contains(tx) || spends.contains(tx) || promotions.hasPendingForHive(hive)) return false;
        boolean ok = treasury.tryReserve(hive, tx, amount, priority); if (ok) setDirty(); return ok;
    }
    public boolean commit(UUID tx) { requireWritable(); if (promotions.contains(tx) || spends.contains(tx)) return false; boolean ok = treasury.commit(tx); if (ok) setDirty(); return ok; }
    public boolean refund(UUID tx) { requireWritable(); if (promotions.contains(tx) || spends.contains(tx)) return false; boolean ok = treasury.refund(tx); if (ok) setDirty(); return ok; }
    public java.util.List<Long> heartPositions(UUID hive) { return ownership.heartPositions(hive); }
    public java.util.List<HiveOwnership.BlockBinding> knownBlocks() { return ownership.snapshot().blocks(); }
    public HiveOwnership.BlockBinding block(long pos) { return ownership.block(pos); }
    public HiveOwnership.EntityBinding entity(UUID id) { return ownership.entity(id); }
    public boolean bindBlock(long pos, UUID instance, UUID hive, HiveOwnership.BlockKind kind) { requireWritable();
        if (promotions.hasPendingForHive(hive) || promotions.claimsBlock(pos, instance)) return false;
        boolean ok = ownership.bindBlock(pos, instance, hive, kind); if (ok) setDirty(); return ok;
    }
    public boolean removeBlock(long pos, UUID instance) { requireWritable(); if (promotions.claimsBlock(pos, instance)) return false; boolean ok = ownership.removeBlock(pos, instance); if (ok) setDirty(); return ok; }
    public boolean bindEntity(UUID id, UUID hive, HiveOwnership.EntityKind kind) { requireWritable();
        if (promotions.hasPendingForHive(hive) || promotions.claimsEntity(id)) return false;
        boolean ok = ownership.bindEntity(id, hive, kind); if (ok) setDirty(); return ok;
    }
    public boolean removeEntity(UUID id, UUID hive) { requireWritable(); if (promotions.claimsEntity(id)) return false; boolean ok = ownership.removeEntity(id, hive); if (ok) setDirty(); return ok; }
    public HiveOwnership.Claim resolve(Collection<UUID> candidates, boolean complete) { return ownership.resolve(candidates, complete); }
}
