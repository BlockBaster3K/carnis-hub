package com.carnis.mod.economy;

import com.carnis.mod.CarnisMod;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import java.io.IOException;
import java.util.UUID;

/** Experimental accounting for explicitly owned basins and digestive organs.
 * Fluid basins use an identity-bearing rim anchor. World files and economy
 * snapshots remain separate: neither live checks nor rollback prove crash atomicity. */
public final class BasinEconomy {
    /** For these births the transaction UUID IS the freshly created child's UUID;
     * target position/instance identify the physical source organ. */
    public static final class Ticket {
        private final HiveEconomyData data; private final UUID hive, tx, sourceInstance;
        private final HiveSpendJournal.Action action; private final long source;
        private final ServerLevel level; private final LivingEntity child;
        private Ticket(HiveEconomyData data, UUID hive, UUID tx, HiveSpendJournal.Action action,
                       long source, UUID sourceInstance, ServerLevel level, LivingEntity child) {
            this.data = data; this.hive = hive; this.tx = tx; this.action = action;
            this.source = source; this.sourceInstance = sourceInstance; this.level = level; this.child = child;
        }
        private HiveEconomyData data() { return data; } private UUID hive() { return hive; }
        private UUID tx() { return tx; } private HiveSpendJournal.Action action() { return action; }
        private long source() { return source; } private UUID sourceInstance() { return sourceInstance; }
    }
    private BasinEconomy() { }
    public static boolean registerFromMember(ServerLevel level, BlockPos basin, LivingEntity builder) {
        UUID hive = HiveFocusGame.memberHive(level, builder);
        if (hive == null || !level.hasChunkAt(basin)
                || !com.carnis.mod.world.GastricBasins.isBasinIntact(level, basin)) return false;
        return registerFluid(level, basin, hive, builder.getUUID().toString(), null);
    }
    public static boolean registerFromHeart(ServerLevel level, BlockPos pos,
            com.carnis.mod.block.entity.PulsingHeartBlockEntity heart, UUID plannedInstance) {
        if (plannedInstance == null || heart.economicHiveId() == null || !level.hasChunkAt(pos)) return false;
        try {
            var data = HiveEconomyStore.attachExisting(level);
            if (HiveGameDiagnostics.heart(level, heart.getBlockPos(), data).status() != HiveGameDiagnostics.Status.MATCH) return false;
            return registerPhysical(level, pos, heart.economicHiveId(), "heart:" + heart.getBlockPos(), plannedInstance);
        } catch (IOException | IllegalStateException failure) { return false; }
    }
    public static boolean registerPhysicalFromMember(ServerLevel level, BlockPos pos, LivingEntity builder) {
        UUID hive = HiveFocusGame.memberHive(level, builder);
        return hive != null && level.hasChunkAt(pos) && registerPhysical(level, pos, hive, builder.getUUID().toString(), null);
    }
    private static boolean registerPhysical(ServerLevel level, BlockPos pos, UUID hive, String source, UUID plannedInstance) {
        try {
            var data = HiveEconomyStore.attachExisting(level);
            if (data.isWriteFailed() || data.hasPendingPromotion(hive)
                    || !(level.getBlockEntity(pos) instanceof com.carnis.mod.block.entity.StomachPoolBlockEntity organ)
                    || organ.isRemoved() || !organ.economicIdentityValid()) return false;
            var old = data.block(pos.asLong());
            if (old != null) return old.kind() == HiveOwnership.BlockKind.DIGESTIVE_ORGAN
                    && old.hive().equals(hive) && hive.equals(organ.economicHiveId())
                    && old.instance().equals(organ.economicInstanceId())
                    && (plannedInstance == null || plannedInstance.equals(old.instance()));
            if (organ.economicHiveId() != null) return false;
            UUID instance = plannedInstance == null ? UUID.randomUUID() : plannedInstance;
            if (!data.bindBlock(pos.asLong(), instance, hive, HiveOwnership.BlockKind.DIGESTIVE_ORGAN)) return false;
            boolean ok = organ.bindEconomicIdentity(hive, instance);
            if (!ok && !data.removeBlock(pos.asLong(), instance)) throw new IllegalStateException("cannot remove failed organ binding");
            CarnisMod.LOGGER.info("[CarnisEconomy] event=physical_organ_bind pos={} hive={} instance={} source={} success={}", pos, hive, instance, source, ok);
            return ok;
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=physical_organ_bind_error pos={} hive={} reason={}", pos, hive, failure.toString());
            return false;
        }
    }
    /** Called before the block entity is destroyed, never on chunk unload. */
    public static void physicalRemoved(ServerLevel level, BlockPos pos) {
        if (!(level.getBlockEntity(pos) instanceof com.carnis.mod.block.entity.StomachPoolBlockEntity organ)
                || !organ.economicIdentityValid() || organ.economicHiveId() == null || organ.economicInstanceId() == null) return;
        try {
            var data = HiveEconomyStore.attachExisting(level);
            var old = data.block(pos.asLong());
            boolean matches = old != null && old.kind() == HiveOwnership.BlockKind.DIGESTIVE_ORGAN
                    && old.hive().equals(organ.economicHiveId()) && old.instance().equals(organ.economicInstanceId());
            boolean removed = matches && data.removeBlock(pos.asLong(), organ.economicInstanceId());
            CarnisMod.LOGGER.info("[CarnisEconomy] event=physical_organ_removed pos={} hive={} instance={} registry_removed={}",
                    pos, organ.economicHiveId(), organ.economicInstanceId(), removed);
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=physical_organ_remove_error pos={} instance={} reason={}", pos, organ.economicInstanceId(), failure.toString());
        }
    }
    /** Only the same hive may upgrade an indexed pool. Never guess from distance. */
    public static boolean mayUpgradePhysical(ServerLevel level, BlockPos pos, LivingEntity builder) {
        if (!(level.getBlockEntity(pos) instanceof com.carnis.mod.block.entity.StomachPoolBlockEntity organ)
                || organ.isRemoved() || !organ.economicIdentityValid()) return false;
        var builderId = HiveNodeIdentity.readEntity(builder.getPersistentData(), builder.getUUID());
        if (!builderId.isValid()) return false;
        try {
            var data = HiveEconomyStore.attachExisting(level);
            var indexed = data.block(pos.asLong());
            if (organ.economicHiveId() == null || indexed == null || !builderId.isBound()) return false;
            UUID hive = HiveFocusGame.memberHive(level, builder);
            var entry = binding(level, pos);
            return hive != null && entry != null && entry.kind() == HiveOwnership.BlockKind.DIGESTIVE_ORGAN
                    && hive.equals(entry.hive()) && data.mayPrepareSpend(hive, HiveSpendJournal.Action.UPGRADE_ORGAN,
                            pos.asLong(), entry.instance());
        } catch (IOException | IllegalStateException failure) { return false; }
    }
    private static BlockPos anchorPos(BlockPos basin, int radius) { return basin.offset(radius, 0, 0); }
    private static boolean anchorMatches(ServerLevel level, BlockPos basin, int radius, HiveOwnership.BlockBinding entry) {
        BlockPos pos = anchorPos(basin, radius);
        if (!level.hasChunkAt(pos) || !level.getBlockState(pos).is(com.carnis.mod.init.ModBlocks.GASTRIC_BASIN_ANCHOR.get())
                || !(level.getBlockEntity(pos) instanceof com.carnis.mod.block.entity.GastricBasinAnchorBlockEntity anchor)
                || anchor.isRemoved() || !anchor.economicIdentityValid() || anchor.centerPosition() == null) return false;
        return anchor.centerPosition().longValue() == basin.asLong() && entry.hive().equals(anchor.economicHiveId())
                && entry.instance().equals(anchor.economicInstanceId());
    }
    private static boolean registerFluid(ServerLevel level, BlockPos basin, UUID hive, String source, UUID plannedInstance) {
        try {
            var data = HiveEconomyStore.attachExisting(level);
            if (data.isWriteFailed() || data.hasPendingPromotion(hive)) return false;
            int radius = com.carnis.mod.world.GastricBasins.basinKind(level, basin);
            if (radius == 0) return false;
            var old = data.block(basin.asLong());
            if (old != null) return old.kind() == HiveOwnership.BlockKind.FLUID_BASIN && old.hive().equals(hive)
                    && (plannedInstance == null || old.instance().equals(plannedInstance)) && anchorMatches(level, basin, radius, old);
            BlockPos pos = anchorPos(basin, radius);
            var oldState = level.getBlockState(pos);
            // Never overwrite an existing anchor, block entity, or a different rim.
            if (!level.hasChunkAt(pos) || !oldState.is(com.carnis.mod.init.ModBlocks.ACID_FLESH.get())
                    || level.getBlockEntity(pos) != null) return false;
            if (!level.setBlockAndUpdate(pos, com.carnis.mod.init.ModBlocks.GASTRIC_BASIN_ANCHOR.get().defaultBlockState())
                    || !(level.getBlockEntity(pos) instanceof com.carnis.mod.block.entity.GastricBasinAnchorBlockEntity anchor)
                    || anchor.isRemoved() || !anchor.economicIdentityValid() || anchor.economicHiveId() != null) {
                CarnisMod.LOGGER.info("[CarnisEconomy] event=basin_anchor_uncertain basin={} anchor={} hive={} reason=placement", basin, pos, hive);
                return false;
            }
            UUID instance = plannedInstance == null ? UUID.randomUUID() : plannedInstance;
            boolean indexed = data.bindBlock(basin.asLong(), instance, hive, HiveOwnership.BlockKind.FLUID_BASIN);
            boolean ok = indexed && anchor.bindEconomicIdentity(hive, instance, basin.asLong());
            if (!ok) {
                if (indexed && !data.removeBlock(basin.asLong(), instance)) throw new IllegalStateException("cannot remove failed basin binding");
                boolean restored = level.setBlockAndUpdate(pos, oldState);
                CarnisMod.LOGGER.info("[CarnisEconomy] event=basin_anchor_rollback basin={} anchor={} hive={} restored={}", basin, pos, hive, restored);
                return false;
            }
            // Position index is separate from the economic identity. Fresh progress is in the anchor.
            com.carnis.mod.world.CarnisWorldData.get(level).addGastricBasin(basin);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=basin_anchor_bind basin={} anchor={} hive={} instance={} source={}", basin, pos, hive, instance, source);
            return true;
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=basin_anchor_error basin={} hive={} reason={}", basin, hive, failure.toString());
            return false;
        }
    }
    /** Unregister only an exact matching anchor when its block is actually replaced. */
    public static void fluidAnchorRemoved(ServerLevel level, BlockPos anchorPos) {
        if (!(level.getBlockEntity(anchorPos) instanceof com.carnis.mod.block.entity.GastricBasinAnchorBlockEntity anchor)
                || !anchor.economicIdentityValid() || anchor.economicHiveId() == null || anchor.centerPosition() == null) return;
        BlockPos basin = BlockPos.of(anchor.centerPosition());
        if (!anchorPos.equals(anchorPos(basin, 1)) && !anchorPos.equals(anchorPos(basin, 2))) return;
        try {
            var data = HiveEconomyStore.attachExisting(level);
            var entry = data.block(basin.asLong());
            boolean matches = entry != null && entry.kind() == HiveOwnership.BlockKind.FLUID_BASIN
                    && entry.hive().equals(anchor.economicHiveId()) && entry.instance().equals(anchor.economicInstanceId());
            boolean removed = matches && data.removeBlock(basin.asLong(), anchor.economicInstanceId());
            if (removed) com.carnis.mod.world.CarnisWorldData.get(level).removeGastricBasin(basin);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=basin_anchor_removed basin={} anchor={} hive={} instance={} registry_removed={}",
                    basin, anchorPos, anchor.economicHiveId(), anchor.economicInstanceId(), removed);
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=basin_anchor_remove_error basin={} anchor={} reason={}", basin, anchorPos, failure.toString());
        }
    }
    public static HiveOwnership.BlockBinding binding(ServerLevel level, BlockPos basin) {
        if (!level.hasChunkAt(basin)) return null;
        try {
            var data = HiveEconomyStore.attachExisting(level);
            if (data.isWriteFailed()) return null;
            var entry = data.block(basin.asLong());
            if (entry == null || data.hasPendingPromotion(entry.hive())) return null;
            if (entry.kind() == HiveOwnership.BlockKind.FLUID_BASIN) {
                int radius = com.carnis.mod.world.GastricBasins.basinKind(level, basin);
                return radius != 0 && anchorMatches(level, basin, radius, entry) ? entry : null;
            }
            if (entry.kind() != HiveOwnership.BlockKind.DIGESTIVE_ORGAN
                    || !(level.getBlockEntity(basin) instanceof com.carnis.mod.block.entity.StomachPoolBlockEntity organ)
                    || organ.isRemoved() || !organ.economicIdentityValid()
                    || !entry.hive().equals(organ.economicHiveId())
                    || !entry.instance().equals(organ.economicInstanceId())) return null;
            return entry;
        } catch (IOException | IllegalStateException failure) { return null; }
    }
    private static com.carnis.mod.block.entity.GastricBasinAnchorBlockEntity verifiedFluidAnchor(ServerLevel level, BlockPos basin) {
        var entry = binding(level, basin);
        if (entry == null || entry.kind() != HiveOwnership.BlockKind.FLUID_BASIN) return null;
        int radius = com.carnis.mod.world.GastricBasins.basinKind(level, basin);
        if (radius == 0) return null;
        return level.getBlockEntity(anchorPos(basin, radius)) instanceof com.carnis.mod.block.entity.GastricBasinAnchorBlockEntity anchor
                && anchorMatches(level, basin, radius, entry) ? anchor : null;
    }
    public record AssemblySnapshot(boolean valid, int prey, int sacrificeTypes) { }
    public static AssemblySnapshot assembly(ServerLevel level, BlockPos basin) {
        var anchor = verifiedFluidAnchor(level, basin);
        return anchor == null ? null : new AssemblySnapshot(anchor.assemblyValid(), anchor.preyCount(), anchor.sacrificeTypeCount());
    }
    public static int noteBasinPrey(ServerLevel level, BlockPos basin) {
        var anchor = verifiedFluidAnchor(level, basin);
        return anchor == null ? -1 : anchor.notePrey();
    }
    public static int noteBasinSacrifice(ServerLevel level, BlockPos basin, String key) {
        var anchor = verifiedFluidAnchor(level, basin);
        return anchor == null ? -1 : anchor.noteSacrifice(key);
    }
    public static boolean resetBasinAssembly(ServerLevel level, BlockPos basin) {
        var anchor = verifiedFluidAnchor(level, basin);
        return anchor != null && anchor.resetAssembly();
    }
    public static UUID owner(ServerLevel level, BlockPos basin) {
        var entry = binding(level, basin);
        return entry == null ? null : entry.hive();
    }
    public static boolean consumePrey(ServerLevel level, BlockPos basin, LivingEntity victim) {
        return consumePrey(level, basin, victim, PreyYieldPolicy.Method.BASIN);
    }
    public static boolean consumePrey(ServerLevel level, BlockPos basin, LivingEntity victim, PreyYieldPolicy.Method method) {
        // A receipt must refer to this loaded dying instance, not a stale UUID or a living animal.
        if (level == null || basin == null || victim == null || victim.level() != level || victim.isRemoved()
                || victim.isAlive() || victim.getPose() != net.minecraft.world.entity.Pose.DYING
                || level.getEntity(victim.getUUID()) != victim) return false;
        UUID hive = owner(level, basin);
        if (hive == null) return false;
        try {
            var data = HiveEconomyStore.attachExisting(level);
            var assessment = PreyClassifier.classify(victim);
            if (assessment.size() == null) {
                CarnisMod.LOGGER.info("[CarnisEconomy] event=basin_prey_rejected pos={} prey={} reason={}", basin, victim.getUUID(), assessment.reason());
                return false;
            }
            long before = data.available(hive);
            boolean ok = data.consumePreyDurably(victim.getUUID(), hive, assessment.size(), method);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=organ_prey pos={} hive={} prey={} size={} method={} success={} credited={} balance={}",
                    basin, hive, victim.getUUID(), assessment.size(), method, ok, data.available(hive) - before, data.available(hive));
            return ok;
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=basin_prey_error pos={} reason={} outcome_unknown=true world_save_atomic=false", basin, failure.toString());
            return false;
        }
    }
    /** A transient ticket ties pre-start refund and commit to this builder, level and site. */
    public static final class BuildTicket {
        private final HiveEconomyData data; private final UUID hive, instance, tx;
        private final HiveSpendJournal.Action action; private final ServerLevel level;
        private final LivingEntity builder; private final long center;
        private final FleshSupportEconomy.Snapshot[] flesh; private boolean started;
        private BuildTicket(HiveEconomyData data, UUID hive, UUID instance, UUID tx, HiveSpendJournal.Action action,
                            ServerLevel level, LivingEntity builder, long center, FleshSupportEconomy.Snapshot[] flesh) {
            this.data=data; this.hive=hive; this.instance=instance; this.tx=tx; this.action=action;
            this.level=level; this.builder=builder; this.center=center; this.flesh=flesh;
        }
        public UUID hive() { return hive; } public UUID instance() { return instance; } public UUID tx() { return tx; }
        public HiveSpendJournal.Action action() { return action; }
    }
    private static HiveSpendJournal.Action basinAction(boolean large) {
        return large ? HiveSpendJournal.Action.BUILD_BASIN_LARGE : HiveSpendJournal.Action.BUILD_BASIN_SMALL;
    }
    /** Living flesh has a visual transition block entity; do not discard any other BE. */
    private static boolean basinCellsSafe(ServerLevel level, BlockPos center, int radius, HiveEconomyData data) {
        for (int x=-radius; x<=radius; x++) for (int z=-radius; z<=radius; z++) {
            BlockPos cell=center.offset(x,0,z);
            if (!level.isInWorldBounds(cell) || !level.hasChunkAt(cell) || data.block(cell.asLong()) != null) return false;
            var state=level.getBlockState(cell); var be=level.getBlockEntity(cell);
            if (state.is(com.carnis.mod.init.ModBlocks.LIVING_FLESH.get())) {
                if (!(be instanceof com.carnis.mod.block.entity.FleshTransitionBlockEntity flesh) || flesh.isRemoved()) return false;
            } else if (state.hasBlockEntity() || be != null) return false;
        }
        return true;
    }
    /** Only living flesh can contain a BE on this path; null slots are non-flesh cells. */
    private static FleshSupportEconomy.Snapshot[] captureBasinFlesh(ServerLevel level, BlockPos center, int radius, UUID hive) {
        int width=radius*2+1, index=0;
        var snapshots=new FleshSupportEconomy.Snapshot[width*width];
        for (int x=-radius; x<=radius; x++) for (int z=-radius; z<=radius; z++,index++) {
            var cell=center.offset(x,0,z);
            if (!level.isInWorldBounds(cell) || !level.hasChunkAt(cell)) return null;
            if (level.getBlockState(cell).is(com.carnis.mod.init.ModBlocks.LIVING_FLESH.get())) {
                snapshots[index]=FleshSupportEconomy.capture(level,cell,hive,null);
                if (snapshots[index] == null) return null;
            }
        }
        return snapshots;
    }
    private static boolean unchangedBasinFlesh(ServerLevel level, BlockPos cell, BuildTicket ticket, int index) {
        if (!level.isInWorldBounds(cell) || !level.hasChunkAt(cell)
                || ticket.data.block(cell.asLong()) != null || ticket.data.claimsPromotionPosition(cell.asLong())
                || ticket.data.claimsSpendPositionExcept(cell.asLong(),ticket.tx)) return false;
        var original=ticket.flesh[index]; var state=level.getBlockState(cell);
        if (original != null) return FleshSupportEconomy.same(level,original,ticket.hive,ticket.tx);
        // Non-flesh cells never gain an unchecked block entity or turn into flesh.
        return !state.is(com.carnis.mod.init.ModBlocks.LIVING_FLESH.get())
                && !state.hasBlockEntity() && level.getBlockEntity(cell) == null;
    }
    private static boolean allBasinFleshUnchanged(ServerLevel level, BlockPos center, BuildTicket ticket) {
        int radius=ticket.action == HiveSpendJournal.Action.BUILD_BASIN_LARGE ? 2 : 1, index=0;
        for (int x=-radius; x<=radius; x++) for (int z=-radius; z<=radius; z++,index++)
            if (!unchangedBasinFlesh(level,center.offset(x,0,z),ticket,index)) return false;
        return true;
    }
    private static boolean pendingBasin(HiveEconomyData data, UUID hive) {
        return data.hasPendingSpend(hive, HiveSpendJournal.Action.BUILD_BASIN_SMALL)
                || data.hasPendingSpend(hive, HiveSpendJournal.Action.BUILD_BASIN_LARGE)
                // Older experimental snapshots only recorded a center; keep these conservative.
                || data.hasPendingSpend(hive, HiveSpendJournal.Action.SMALL_ORGAN)
                || data.hasPendingSpend(hive, HiveSpendJournal.Action.LARGE_ORGAN);
    }
    /** Scheduling hint only: terrain and spacing remain the caller's responsibility. */
    public static boolean mayBuildBasin(ServerLevel level, BlockPos center, LivingEntity builder, boolean large) {
        if (center == null || builder == null || !builder.isAlive() || builder.isRemoved()) return false;
        UUID hive=HiveFocusGame.memberHive(level,builder); if (hive == null) return false;
        try {
            var data=HiveEconomyStore.attachExisting(level);
            return !pendingBasin(data,hive) && data.mayPrepareSpend(hive, basinAction(large), center.asLong(), UUID.randomUUID())
                    && basinCellsSafe(level,center,large ? 2 : 1,data)
                    && captureBasinFlesh(level,center,large ? 2 : 1,hive) != null;
        } catch (IOException | IllegalStateException failure) { return false; }
    }
    public static BuildTicket beginBasinBuild(ServerLevel level, BlockPos pos, LivingEntity builder, boolean large) {
        if (!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        if (!mayBuildBasin(level,pos,builder,large)) return null;
        UUID hive=HiveFocusGame.memberHive(level,builder);
        try {
            var data=HiveEconomyStore.attachExisting(level); UUID tx=UUID.randomUUID(), instance=UUID.randomUUID();
            if (hive == null) return null;
            var flesh=captureBasinFlesh(level,pos,large ? 2 : 1,hive); if (flesh == null) return null;
            var action=basinAction(large);
            var plan=HiveSpendJournal.Plan.initialPriceAt(tx,hive,action,pos.asLong(),instance);
            var result=data.prepareSpendDurably(plan);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=basin_build_prepare basin={} hive={} builder={} instance={} tx={} amount={} result={}",
                    pos,hive,builder.getUUID(),instance,tx,plan.cost(),result);
            return result == HiveSpendJournal.Result.APPLIED ? new BuildTicket(data,hive,instance,tx,action,level,builder,pos.asLong(),flesh) : null;
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=basin_build_prepare_error basin={} hive={} reason={}",pos,hive,failure.toString()); return null;
        }
    }
    private static boolean matchesBasin(ServerLevel level, BlockPos pos, BuildTicket t) {
        if (t == null || t.level != level || pos.asLong() != t.center) return false;
        var e=t.data.spend(t.tx); if (e == null || e.state() != HiveSpendJournal.State.HELD) return false;
        var p=e.plan(); return p.action() == t.action && p.cost() == t.action.price() && t.hive.equals(p.hive())
                && p.targetPosition() != null && p.targetPosition().longValue() == t.center && t.instance.equals(p.targetInstance());
    }
    public static boolean startBasinBuild(ServerLevel level, BlockPos pos, LivingEntity builder, BuildTicket ticket) {
        if (!matchesBasin(level,pos,ticket) || ticket.started || ticket.builder != builder
                || !ticket.hive.equals(HiveFocusGame.memberHive(level,builder)) || ticket.data.isWriteFailed()
                || ticket.data.hasPendingPromotion(ticket.hive)
                || !basinCellsSafe(level,pos,ticket.action == HiveSpendJournal.Action.BUILD_BASIN_LARGE ? 2 : 1,ticket.data)
                || !allBasinFleshUnchanged(level,pos,ticket)) return false;
        ticket.started=true; return true;
    }
    /** Recheck the captured living-flesh identity immediately before replacing each cell. */
    public static boolean canReplaceBasinCell(ServerLevel level, BlockPos center, BlockPos cell, BuildTicket ticket) {
        if (!matchesBasin(level,center,ticket) || !ticket.started || ticket.data.isWriteFailed()
                || ticket.data.hasPendingPromotion(ticket.hive)) return false;
        int radius=ticket.action == HiveSpendJournal.Action.BUILD_BASIN_LARGE ? 2 : 1;
        int index=0;
        for (int x=-radius; x<=radius; x++) for (int z=-radius; z<=radius; z++,index++)
            if (center.offset(x,0,z).equals(cell)) return unchangedBasinFlesh(level,cell,ticket,index);
        return false;
    }
    public static boolean bindBuiltBasin(ServerLevel level, BlockPos basin, LivingEntity builder, BuildTicket ticket) {
        return matchesBasin(level,basin,ticket) && ticket.started && ticket.builder == builder
                && ticket.hive.equals(HiveFocusGame.memberHive(level,builder))
                && com.carnis.mod.world.GastricBasins.basinKind(level,basin) == (ticket.action == HiveSpendJournal.Action.BUILD_BASIN_LARGE ? 2 : 1)
                && registerFluid(level,basin,ticket.hive,builder.getUUID().toString(),ticket.instance);
    }
    /** Only an unstarted action can be refunded. Restored blocks do not undo fluid/callback effects. */
    public static boolean settleBasinBuild(ServerLevel level, BlockPos basin, BuildTicket ticket, boolean success, boolean noWorldAction) {
        if (!matchesBasin(level,basin,ticket)) return false;
        var current=ticket.data.block(basin.asLong());
        boolean valid=success ? ticket.started && current != null && ticket.hive.equals(current.hive())
                && ticket.instance.equals(current.instance()) && binding(level,basin) != null
                : !ticket.started && noWorldAction && current == null;
        if (!valid) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=basin_build_uncertain basin={} hive={} instance={} tx={} no_world_action={} held=true",
                    basin,ticket.hive,ticket.instance,ticket.tx,noWorldAction); return false;
        }
        var result=ticket.data.settleSpend(ticket.tx,success ? HiveSpendJournal.Evidence.SUCCEEDED : HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT);
        if (result != HiveSpendJournal.Result.APPLIED) throw new IllegalStateException("cannot settle basin build " + ticket.tx);
        ticket.data.flushDurably();
        CarnisMod.LOGGER.info("[CarnisEconomy] event=basin_build_settle basin={} hive={} tx={} action={} success={} world_save_atomic=false",
                basin,ticket.hive,ticket.tx,ticket.action,success); return true;
    }
    public record UpgradeTicket(HiveEconomyData data, UUID hive, UUID instance, UUID tx) { }
    /** The hold is persisted before replacing the pool; no cross-file atomicity is implied. */
    public static UpgradeTicket beginUpgrade(ServerLevel level, BlockPos pos, LivingEntity builder) {
        if (!mayUpgradePhysical(level, pos, builder)) return null;
        var current = binding(level, pos);
        if (current == null || current.kind() != HiveOwnership.BlockKind.DIGESTIVE_ORGAN) return null;
        try {
            var data = HiveEconomyStore.attachExisting(level);
            UUID tx = UUID.randomUUID();
            var plan = HiveSpendJournal.Plan.initialPriceAt(tx, current.hive(), HiveSpendJournal.Action.UPGRADE_ORGAN, pos.asLong(), current.instance());
            var result = data.prepareSpendDurably(plan);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=upgrade_prepare pos={} hive={} instance={} tx={} price={} result={} available={} reserve={}",
                    pos, current.hive(), current.instance(), tx, plan.cost(), result, data.available(current.hive()), data.reserve(current.hive()));
            return result == HiveSpendJournal.Result.APPLIED ? new UpgradeTicket(data, current.hive(), current.instance(), tx) : null;
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=upgrade_prepare_error pos={} reason={}", pos, failure.toString());
            return null;
        }
    }
    /** Refund only if the original physical instance still matches. Otherwise retain the hold. */
    public static boolean settleUpgrade(ServerLevel level, BlockPos pos, UpgradeTicket ticket, boolean success) {
        var current = binding(level, pos);
        if (current == null || current.kind() != HiveOwnership.BlockKind.DIGESTIVE_ORGAN
                || !ticket.hive().equals(current.hive())
                || (success == ticket.instance().equals(current.instance()))) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=upgrade_uncertain pos={} hive={} tx={} held=true", pos, ticket.hive(), ticket.tx());
            return false;
        }
        var evidence = success ? HiveSpendJournal.Evidence.SUCCEEDED : HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT;
        var result = ticket.data().settleSpend(ticket.tx(), evidence);
        if (result != HiveSpendJournal.Result.APPLIED) throw new IllegalStateException("cannot settle upgrade " + ticket.tx());
        ticket.data().flushDurably();
        CarnisMod.LOGGER.info("[CarnisEconomy] event=upgrade_settle pos={} hive={} tx={} success={} available={} world_save_atomic=false",
                pos, ticket.hive(), ticket.tx(), success, ticket.data().available(ticket.hive()));
        return true;
    }
    /** Quote and persist the hold, physical source and child UUID before insertion. */
    public static Ticket begin(ServerLevel level, BlockPos source, HiveSpendJournal.Action action, LivingEntity child) {
        if (!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        boolean maw = action == HiveSpendJournal.Action.MAW_LARVA;
        if (!maw && action != HiveSpendJournal.Action.BASIN_FLESHBORN
                && action != HiveSpendJournal.Action.BASIN_SKYSTALKER)
            throw new IllegalArgumentException("invalid basin birth action");
        if (child == null || !child.isAlive() || child.isRemoved() || level.getEntity(child.getUUID()) != null) return null;
        var b = binding(level, source);
        if (b == null || (maw ? b.kind() != HiveOwnership.BlockKind.DIGESTIVE_ORGAN
                || !level.getBlockState(source).is(com.carnis.mod.init.ModBlocks.ABYSSAL_MAW.get())
                : b.kind() != HiveOwnership.BlockKind.FLUID_BASIN)) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=basin_birth_skipped pos={} action={} reason=unowned_or_wrong_source", source, action); return null;
        }
        try {
            var data = HiveEconomyStore.attachExisting(level);
            var identity = HiveNodeIdentity.readEntity(child.getPersistentData(), child.getUUID());
            if (!identity.isValid() || identity.isBound() || data.entity(child.getUUID()) != null) return null;
            if (data.hasPendingSpend(b.hive(), action)) {
                CarnisMod.LOGGER.info("[CarnisEconomy] event=basin_birth_blocked hive={} action={} reason=pending_birth", b.hive(), action);
                return null;
            }
            UUID tx = child.getUUID(); // diagnostic link survives without changing the snapshot schema
            var plan = HiveSpendJournal.Plan.initialPriceAt(tx, b.hive(), action, source.asLong(), b.instance());
            var result = data.prepareSpendDurably(plan);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=basin_birth_prepare source={} source_instance={} hive={} child={} tx={} action={} amount={} result={}",
                    source, b.instance(), b.hive(), child.getUUID(), tx, action, plan.cost(), result);
            return result == HiveSpendJournal.Result.APPLIED ? new Ticket(data, b.hive(), tx, action, source.asLong(), b.instance(), level, child) : null;
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=basin_birth_prepare_error pos={} action={} child={} reason={} spawn_started=false",
                    source, action, child.getUUID(), failure.toString()); return null;
        }
    }
    private static boolean ticketMatches(ServerLevel level, Ticket ticket, LivingEntity entity) {
        if (ticket == null || entity == null || ticket.level != level || ticket.child != entity
                || !ticket.tx().equals(entity.getUUID())) return false;
        var e = ticket.data().spend(ticket.tx()); if (e == null || e.state() != HiveSpendJournal.State.HELD) return false;
        var p = e.plan(); return p.action() == ticket.action() && ticket.hive().equals(p.hive())
                && p.targetPosition() != null && p.targetPosition().longValue() == ticket.source()
                && ticket.sourceInstance().equals(p.targetInstance());
    }
    /** Entity must be the freshly created result. An uncertain exception retains its hold. */
    public static boolean spawn(ServerLevel level, Ticket ticket, LivingEntity entity) {
        if (!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        if (!ticketMatches(level, ticket, entity)) return false;
        var identity = HiveNodeIdentity.readEntity(entity.getPersistentData(), entity.getUUID());
        if (!entity.isAlive() || entity.isRemoved() || level.getEntity(entity.getUUID()) != null
                || !identity.isValid() || identity.isBound() || ticket.data().entity(entity.getUUID()) != null) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=basin_birth_uncertain tx={} reason=child_changed held=true", ticket.tx()); return false;
        }
        var source = BlockPos.of(ticket.source());
        var current = binding(level, source);
        if (current == null || !ticket.hive().equals(current.hive()) || !ticket.sourceInstance().equals(current.instance())
                || (ticket.action() == HiveSpendJournal.Action.MAW_LARVA
                    ? current.kind() != HiveOwnership.BlockKind.DIGESTIVE_ORGAN
                        || !level.getBlockState(source).is(com.carnis.mod.init.ModBlocks.ABYSSAL_MAW.get())
                    : current.kind() != HiveOwnership.BlockKind.FLUID_BASIN)) {
            // No insertion or binding has been attempted by this method.
            settleBirth(ticket, false);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=basin_birth_skipped source={} tx={} reason=source_changed_before_spawn", source, ticket.tx());
            return false;
        }
        if (!HiveFocusGame.bindProduced(level, ticket.hive(), entity)) {
            var registered = ticket.data().entity(entity.getUUID());
            if (registered != null && (!ticket.hive().equals(registered.hive())
                    || registered.kind() != HiveOwnership.EntityKind.MEMBER
                    || !HiveFocusGame.forgetUnspawned(level, ticket.hive(), entity))) {
                CarnisMod.LOGGER.info("[CarnisEconomy] event=basin_birth_uncertain source={} tx={} reason=bind_cleanup held=true", source, ticket.tx()); return false;
            }
            settleBirth(ticket, false); return false;
        }
        final boolean spawned;
        try { spawned = level.addFreshEntity(entity); }
        catch (RuntimeException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=basin_birth_exception source={} hive={} action={} tx={} reason={} held=true",
                    source, ticket.hive(), ticket.action(), ticket.tx(), failure.toString()); throw failure;
        }
        if (!spawned && !HiveFocusGame.forgetUnspawned(level, ticket.hive(), entity)) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=basin_birth_uncertain source={} tx={} reason=unbind held=true", source, ticket.tx()); return false;
        }
        if (spawned && !ticket.hive().equals(HiveFocusGame.memberHive(level, entity))) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=basin_birth_uncertain source={} tx={} reason=member_mismatch held=true", source, ticket.tx()); return false;
        }
        settleBirth(ticket, spawned);
        return spawned;
    }
    private static void settleBirth(Ticket ticket, boolean spawned) {
        var result = ticket.data().settleSpend(ticket.tx(), spawned ? HiveSpendJournal.Evidence.SUCCEEDED : HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT);
        if (result != HiveSpendJournal.Result.APPLIED) throw new IllegalStateException("cannot settle basin birth " + ticket.tx());
        ticket.data().flushDurably();
        CarnisMod.LOGGER.info("[CarnisEconomy] event=basin_birth_settle source={} source_instance={} hive={} action={} child={} spawned={} world_save_atomic=false",
                BlockPos.of(ticket.source()), ticket.sourceInstance(), ticket.hive(), ticket.action(), ticket.tx(), spawned);
    }
}
