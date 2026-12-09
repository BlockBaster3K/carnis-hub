package com.carnis.mod.economy;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.UUID;

/** One-operation accounting; a game adapter must prove the world outcome. */
public final class HiveSpendJournal {
    /** Initial test prices, not measured game balance. */
    public enum Action {
        INFECT_BLOCK(5, false), SMALL_ORGAN(50, false), LARGE_ORGAN(100, false),
        UPGRADE_ORGAN(120, false), LARVA(80, false), REINFORCEMENT_LIGHT(25, true),
        REINFORCEMENT_HEAVY(35, true), FLESHBORN(40, false), SKYSTALKER(80, false),
        SENTINEL(120, true), AMALGAM(200, false), HEART_EYE(50, false), HEART_POOL(50, false), HEART_LARVA(80, false), HEART_PILLAR(100, false), UPGRADE_DOME(120, false),
        BASIN_FLESHBORN(40, false), BASIN_SKYSTALKER(80, false), MAW_LARVA(80, false), BULB_BIRTH(25, false), BUILD_SPIRE(100, false), BUILD_WHIP(50, false), BUILD_BASIN_SMALL(50, false), BUILD_BASIN_LARGE(100, false), BUILD_BLOOMER(100, false), BUILD_SYNAPTIC_PYLON(100, false), BUILD_RIB_X(100, false), BUILD_RIB_Z(100, false), SEED_FLESH(5, false), GROW_VEIN_DOWN(5, false), GROW_VEIN_UP(5, false),
        GROW_VEIN_NORTH(5, false), GROW_VEIN_SOUTH(5, false), GROW_VEIN_WEST(5, false), GROW_VEIN_EAST(5, false),
        ABSORB_NORTH(0, false), ABSORB_SOUTH(0, false), ABSORB_WEST(0, false), ABSORB_EAST(0, false), ABSORB_UP(0, false), ABSORB_DOWN(0, false),
        REINFECT_NORTH(5, false), REINFECT_SOUTH(5, false), REINFECT_WEST(5, false), REINFECT_EAST(5, false), REINFECT_UP(5, false), REINFECT_DOWN(5, false),
        GROW_VEIN_SOURCE_DOWN(0, false), GROW_VEIN_SOURCE_UP(0, false), GROW_VEIN_SOURCE_NORTH(0, false),
        GROW_VEIN_SOURCE_SOUTH(0, false), GROW_VEIN_SOURCE_WEST(0, false), GROW_VEIN_SOURCE_EAST(0, false), BUILD_BULB(5, false), GROW_BULB(5, false),
        HEART_EYE_SUPPORTED(50, false), HEART_POOL_SUPPORTED(50, false), HEART_PILLAR_SUPPORTED(100, false), SEED_BUFFER(5, false), HEART_SEED_BUFFER(0, false), HEART_SEED_FLESH(0, false);
        private final long price;
        private final boolean emergency;
        Action(long price, boolean emergency) { this.price = price; this.emergency = emergency; }
        public long price() { return price; }
        public TreasuryLedger.Priority priority() { return emergency ? TreasuryLedger.Priority.EMERGENCY : TreasuryLedger.Priority.GROWTH; }
    }
    public enum State { HELD, COMMITTED, REFUNDED }
    public enum Evidence { SUCCEEDED, FAILED_WITHOUT_EFFECT, UNKNOWN }
    public enum Result { APPLIED, ALREADY_APPLIED, CONFLICT, NO_FUNDS, UNKNOWN_HIVE, NO_TRANSACTION, DEFER }
    /** Store the original price to support future configuration changes. */
    public record Plan(UUID transaction, UUID hive, Action action, long cost, Long targetPosition, UUID targetInstance,
                       Long sourcePosition, UUID sourceInstance) {
        public Plan {
            Objects.requireNonNull(transaction); Objects.requireNonNull(hive); Objects.requireNonNull(action);
            if (cost < 0 || cost == 0 && !freeGrowth(action) || (targetPosition == null) != (targetInstance == null)
                    || (action == Action.SEED_FLESH || action == Action.SEED_BUFFER || (action == Action.HEART_SEED_BUFFER || action == Action.HEART_SEED_FLESH) || veinFace(action) != null || absorbFace(action) != null || reinfectFace(action) != null || action == Action.UPGRADE_DOME || action == Action.BULB_BIRTH || action == Action.BUILD_BULB || action == Action.GROW_BULB || action == Action.BUILD_SPIRE || action == Action.BUILD_WHIP || action == Action.BUILD_BASIN_SMALL || action == Action.BUILD_BASIN_LARGE || action == Action.BUILD_BLOOMER || action == Action.BUILD_SYNAPTIC_PYLON || action == Action.BUILD_RIB_X || action == Action.BUILD_RIB_Z || heartSupported(action)) && targetPosition == null)
                throw new IllegalArgumentException("invalid price or incomplete target");
            if ((sourcePosition == null) != (sourceInstance == null) || (sourceAwareVein(action) || action == Action.BUILD_BULB || action == Action.GROW_BULB || (action == Action.HEART_SEED_BUFFER || action == Action.HEART_SEED_FLESH)) != (sourcePosition != null))
                throw new IllegalArgumentException("invalid action source");
            if (action == Action.HEART_SEED_BUFFER || action == Action.HEART_SEED_FLESH) {
                var target = net.minecraft.core.BlockPos.of(targetPosition);
                var source = net.minecraft.core.BlockPos.of(sourcePosition);
                int dx = target.getX()-source.getX(), dz = target.getZ()-source.getZ();
                if (cost != 0 || action == Action.HEART_SEED_FLESH && !transaction.equals(targetInstance) || target.getY() != source.getY()-1 || Math.max(Math.abs(dx),Math.abs(dz)) > 3
                        || dx == 0 && dz == 0 || !(dx == 0 || dz == 0 || Math.abs(dx)==Math.abs(dz)))
                    throw new IllegalArgumentException("heart buffer outside birth star");
            }
            if (action == Action.BUILD_BULB && (!transaction.equals(targetInstance) || cost != action.price()))
                throw new IllegalArgumentException("invalid bulb construction identity or price");
            if (action == Action.GROW_BULB && (!transaction.equals(targetInstance) || cost != action.price()
                    || sourcePosition.longValue() != net.minecraft.core.BlockPos.of(targetPosition).offset(0, -1, 0).asLong()))
                throw new IllegalArgumentException("invalid bulb growth source, identity or price");
            if (sourceAwareVein(action) && (sourcePosition.equals(targetPosition)
                    || sourcePosition.longValue() == net.minecraft.core.BlockPos.of(targetPosition).relative(veinFace(action)).asLong()))
                throw new IllegalArgumentException("vein source overlaps target or support");
        }
        public Plan(UUID tx, UUID hive, Action action, long cost, Long target, UUID instance) {
            this(tx, hive, action, cost, target, instance, null, null);
        }
        public Plan(UUID tx, UUID hive, Action action, long cost) { this(tx, hive, action, cost, null, null); }
        public static Plan initialPrice(UUID tx, UUID hive, Action action) {
            return new Plan(tx, hive, action, Objects.requireNonNull(action).price());
        }
        public static Plan initialPriceAt(UUID tx, UUID hive, Action action, long position, UUID instance) {
            return new Plan(tx, hive, action, Objects.requireNonNull(action).price(), position, Objects.requireNonNull(instance));
        }
        public static Plan veinWithSource(UUID tx, UUID hive, net.minecraft.core.Direction face, long target,
                                          long source, UUID sourceInstance) {
            var action = veinSourceAction(face);
            return new Plan(tx, hive, action, action.price(), target, tx, source, Objects.requireNonNull(sourceInstance));
        }
    }
    /** Only these new operations may omit a monetary hold; historical paid receipts remain valid. */
    public static boolean freeGrowth(Action action) {
        return sourceAwareVein(action) || absorbFace(action) != null || action == Action.HEART_SEED_BUFFER || action == Action.HEART_SEED_FLESH;
    }
    public static boolean validGrowthReceipt(Action action, long cost) {
        return cost == 5 || cost == 0 && freeGrowth(action);
    }
    public static boolean heartSupported(Action action) {
        return action == Action.HEART_EYE_SUPPORTED || action == Action.HEART_POOL_SUPPORTED || action == Action.HEART_PILLAR_SUPPORTED;
    }
    public static boolean sourceAwareVein(Action action) {
        return switch (action) {
            case GROW_VEIN_SOURCE_DOWN, GROW_VEIN_SOURCE_UP, GROW_VEIN_SOURCE_NORTH,
                 GROW_VEIN_SOURCE_SOUTH, GROW_VEIN_SOURCE_WEST, GROW_VEIN_SOURCE_EAST -> true;
            default -> false;
        };
    }
    public static Action veinSourceAction(net.minecraft.core.Direction face) {
        return switch (Objects.requireNonNull(face)) {
            case DOWN -> Action.GROW_VEIN_SOURCE_DOWN; case UP -> Action.GROW_VEIN_SOURCE_UP;
            case NORTH -> Action.GROW_VEIN_SOURCE_NORTH; case SOUTH -> Action.GROW_VEIN_SOURCE_SOUTH;
            case WEST -> Action.GROW_VEIN_SOURCE_WEST; case EAST -> Action.GROW_VEIN_SOURCE_EAST;
        };
    }
    public static net.minecraft.core.Direction veinFace(Action action) {
        return switch (action) {
            case GROW_VEIN_DOWN, GROW_VEIN_SOURCE_DOWN -> net.minecraft.core.Direction.DOWN;
            case GROW_VEIN_UP, GROW_VEIN_SOURCE_UP -> net.minecraft.core.Direction.UP;
            case GROW_VEIN_NORTH, GROW_VEIN_SOURCE_NORTH -> net.minecraft.core.Direction.NORTH;
            case GROW_VEIN_SOUTH, GROW_VEIN_SOURCE_SOUTH -> net.minecraft.core.Direction.SOUTH;
            case GROW_VEIN_WEST, GROW_VEIN_SOURCE_WEST -> net.minecraft.core.Direction.WEST;
            case GROW_VEIN_EAST, GROW_VEIN_SOURCE_EAST -> net.minecraft.core.Direction.EAST;
            default -> null;
        };
    }
    public static Action veinAction(net.minecraft.core.Direction face) {
        return switch (Objects.requireNonNull(face)) {
            case DOWN -> Action.GROW_VEIN_DOWN; case UP -> Action.GROW_VEIN_UP;
            case NORTH -> Action.GROW_VEIN_NORTH; case SOUTH -> Action.GROW_VEIN_SOUTH;
            case WEST -> Action.GROW_VEIN_WEST; case EAST -> Action.GROW_VEIN_EAST;
        };
    }
    /** Face from converted host toward the exact source vein. */
    public static net.minecraft.core.Direction absorbFace(Action action) {
        return switch (action) {
            case ABSORB_DOWN -> net.minecraft.core.Direction.DOWN; case ABSORB_UP -> net.minecraft.core.Direction.UP;
            case ABSORB_NORTH -> net.minecraft.core.Direction.NORTH; case ABSORB_SOUTH -> net.minecraft.core.Direction.SOUTH;
            case ABSORB_WEST -> net.minecraft.core.Direction.WEST; case ABSORB_EAST -> net.minecraft.core.Direction.EAST;
            default -> null;
        };
    }
    public static Action absorbAction(net.minecraft.core.Direction face) {
        return switch (Objects.requireNonNull(face)) {
            case DOWN -> Action.ABSORB_DOWN; case UP -> Action.ABSORB_UP;
            case NORTH -> Action.ABSORB_NORTH; case SOUTH -> Action.ABSORB_SOUTH;
            case WEST -> Action.ABSORB_WEST; case EAST -> Action.ABSORB_EAST;
        };
    }
    public static net.minecraft.core.Direction reinfectFace(Action action) {
        return switch (action) {
            case REINFECT_DOWN -> net.minecraft.core.Direction.DOWN; case REINFECT_UP -> net.minecraft.core.Direction.UP;
            case REINFECT_NORTH -> net.minecraft.core.Direction.NORTH; case REINFECT_SOUTH -> net.minecraft.core.Direction.SOUTH;
            case REINFECT_WEST -> net.minecraft.core.Direction.WEST; case REINFECT_EAST -> net.minecraft.core.Direction.EAST;
            default -> null;
        };
    }
    public static Action reinfectAction(net.minecraft.core.Direction face) {
        return switch (Objects.requireNonNull(face)) {
            case DOWN -> Action.REINFECT_DOWN; case UP -> Action.REINFECT_UP;
            case NORTH -> Action.REINFECT_NORTH; case SOUTH -> Action.REINFECT_SOUTH;
            case WEST -> Action.REINFECT_WEST; case EAST -> Action.REINFECT_EAST;
        };
    }
    public record Entry(Plan plan, State state) {
        public Entry { Objects.requireNonNull(plan); Objects.requireNonNull(state); }
    }
    private final Map<UUID, Entry> entries = new HashMap<>();
    // Reverse index is derived from journal entries, not serialized. Retain duplicates so ambiguity fails closed.
    private final Map<UUID, java.util.Set<UUID>> ribInstances = new HashMap<>();
    private final Map<Long, java.util.Set<UUID>> ribCells = new HashMap<>();
    private void indexRib(Plan plan) {
        if ((plan.action() == Action.BUILD_RIB_X || plan.action() == Action.BUILD_RIB_Z) && plan.targetInstance() != null) {
            ribInstances.computeIfAbsent(plan.targetInstance(), ignored -> new java.util.HashSet<>()).add(plan.transaction());
            long[] positions=positions(plan);
            for(int i=0;i<5;i++) ribCells.computeIfAbsent(positions[i], ignored -> new java.util.HashSet<>()).add(plan.transaction());
        }
    }
    /** An unbound replacement cannot masquerade as legacy while a planned central index exists. */
    public boolean hasIndexedRibAt(long position,java.util.function.LongFunction<HiveOwnership.BlockBinding> lookup) {
        var ids=ribCells.get(position); if(ids==null)return false;
        for(var id:ids) {
            var e=entries.get(id); if(e==null || e.state()==State.REFUNDED)continue;
            var p=e.plan(); var b=lookup.apply(p.targetPosition());
            if(b!=null && b.kind()==HiveOwnership.BlockKind.RIB && p.hive().equals(b.hive()) && p.targetInstance().equals(b.instance()))return true;
        }
        return false;
    }
    /** Unique non-refunded receipt for this rib identity, or null if missing/ambiguous. */
    public Entry uniqueRibInstance(UUID instance) {
        if (instance == null) return null;
        var ids=ribInstances.get(instance); if (ids == null) return null;
        Entry found=null;
        for (UUID id:ids) {
            var entry=entries.get(id); if (entry == null || entry.state() == State.REFUNDED) continue;
            if (found != null) return null; found=entry;
        }
        return found;
    }
    // Includes HELD and COMMITTED constructions; rebuilt and validated on load.
    private final java.util.Set<UUID> consumedBulbBuilders = new java.util.HashSet<>();
    // Position claims are consulted by infection random ticks; keep lookups constant-time.
    private final Map<Long, UUID> heldPositions = new HashMap<>();
    private final java.util.Set<Long> heldSeedPositions = new java.util.HashSet<>();
    public boolean claimsSeedPosition(long position) { return heldSeedPositions.contains(position); }
    private final java.util.Set<Long> heldVeinPositions = new java.util.HashSet<>();
    private record HeldAction(UUID hive, Action action) { }
    private final Map<HeldAction, Integer> heldActionCounts = new HashMap<>();
    private final Map<UUID, Integer> heldCounts = new HashMap<>();
    public boolean hasAnyHeld(UUID hive) { return heldCounts.containsKey(Objects.requireNonNull(hive)); }
    private final Map<UUID, Integer> heldVeinCounts = new HashMap<>();
    private final Map<UUID, Integer> heldAbsorptionCounts = new HashMap<>();
    private final Map<UUID, Integer> heldReinfectionCounts = new HashMap<>();
    public boolean claimsVeinPosition(long position) { return heldVeinPositions.contains(position); }
    public boolean contains(UUID tx) { return entries.containsKey(Objects.requireNonNull(tx)); }
    public Entry get(UUID tx) { return entries.get(Objects.requireNonNull(tx)); }
    /** Dome plans claim the core AND the four diagonal cells, deterministically from the persisted target. */
    public static long[] positions(Plan plan) {
        if (plan.targetPosition() == null) return new long[0];
        long core = plan.targetPosition();
        var face = veinFace(plan.action());
        if (face != null) {
            long support = net.minecraft.core.BlockPos.of(core).relative(face).asLong();
            return plan.sourcePosition() == null ? new long[] { core, support }
                    : new long[] { core, support, plan.sourcePosition() };
        }
        if (plan.action() == Action.HEART_SEED_BUFFER || plan.action() == Action.HEART_SEED_FLESH) return new long[] { core, plan.sourcePosition() };
        var sourceFace = absorbFace(plan.action());
        if (sourceFace == null) sourceFace = reinfectFace(plan.action());
        if (sourceFace != null) return new long[] { core, net.minecraft.core.BlockPos.of(core).relative(sourceFace).asLong() };
        if (plan.action() == Action.BUILD_BULB || plan.action() == Action.GROW_BULB || heartSupported(plan.action())) {
            return new long[] { core, net.minecraft.core.BlockPos.of(core).offset(0, -1, 0).asLong() };
        }
        if (plan.action() == Action.BUILD_BASIN_SMALL || plan.action() == Action.BUILD_BASIN_LARGE) {
            var center = net.minecraft.core.BlockPos.of(core);
            int radius = plan.action() == Action.BUILD_BASIN_LARGE ? 2 : 1;
            long[] cells = new long[(2 * radius + 1) * (2 * radius + 1)]; int index = 0;
            for (int dx = -radius; dx <= radius; dx++) for (int dz = -radius; dz <= radius; dz++)
                cells[index++] = center.offset(dx, 0, dz).asLong();
            return cells;
        }
        if (plan.action() == Action.BUILD_RIB_X || plan.action() == Action.BUILD_RIB_Z) {
            var pos = net.minecraft.core.BlockPos.of(core);
            long[] cells = new long[10];
            for (int i=-2;i<=2;i++) {
                var cell=pos.offset(plan.action() == Action.BUILD_RIB_X ? i : 0,0,plan.action() == Action.BUILD_RIB_Z ? i : 0);
                cells[i+2]=cell.asLong(); cells[i+7]=cell.offset(0,-1,0).asLong();
            }
            return cells;
        }
        if (plan.action() == Action.BUILD_SYNAPTIC_PYLON) {
            var pos = net.minecraft.core.BlockPos.of(core);
            return new long[] { pos.offset(0,-1,0).asLong(), core, pos.offset(0,1,0).asLong(),
                    pos.offset(0,2,0).asLong(), pos.offset(0,3,0).asLong() };
        }
        if (plan.action() == Action.BUILD_BLOOMER) {
            var pos = net.minecraft.core.BlockPos.of(core);
            return new long[] { pos.offset(0,-1,0).asLong(), core, pos.offset(0,1,0).asLong(),
                    pos.offset(0,2,0).asLong(), pos.offset(0,3,0).asLong() };
        }
        if (plan.action() == Action.BUILD_WHIP) {
            var support = net.minecraft.core.BlockPos.of(core);
            return new long[] { core, support.offset(0, 1, 0).asLong(), support.offset(0, 2, 0).asLong() };
        }
        if (plan.action() == Action.BUILD_SPIRE) {
            var support = net.minecraft.core.BlockPos.of(core);
            return new long[] { core, support.offset(0, 1, 0).asLong(), support.offset(0, 2, 0).asLong(), support.offset(0, 3, 0).asLong() };
        }
        if (plan.action() != Action.UPGRADE_DOME) return new long[] { core };
        var pos = net.minecraft.core.BlockPos.of(core);
        return new long[] { core, pos.offset(-1, 0, -1).asLong(), pos.offset(-1, 0, 1).asLong(),
                pos.offset(1, 0, -1).asLong(), pos.offset(1, 0, 1).asLong() };
    }
    public boolean claimsTarget(long position) {
        return heldPositions.containsKey(position);
    }
    public boolean claimsTargetExcept(long position, UUID transaction) {
        UUID holder = heldPositions.get(position);
        return holder != null && !holder.equals(Objects.requireNonNull(transaction));
    }
    private boolean overlaps(Plan plan) {
        for (long position : positions(plan)) if (claimsTarget(position)) return true;
        return false;
    }
    public boolean hasHeldFor(UUID hive, Action action) {
        Objects.requireNonNull(hive); Objects.requireNonNull(action);
        return heldActionCounts.containsKey(new HeldAction(hive, action));
    }
    public boolean hasHeldVeinGrowth(UUID hive) {
        Objects.requireNonNull(hive);
        return heldVeinCounts.containsKey(hive);
    }
    public boolean hasHeldAbsorption(UUID hive) {
        Objects.requireNonNull(hive);
        return heldAbsorptionCounts.containsKey(hive);
    }
    public boolean hasHeldReinfection(UUID hive) { return heldReinfectionCounts.containsKey(Objects.requireNonNull(hive)); }
    /** An accepted hatch must not be replayed if an older chunk restores the same bulb. */
    public boolean hasConsumedBulb(UUID instance) {
        Objects.requireNonNull(instance);
        return entries.values().stream().anyMatch(e -> e.state() != State.REFUNDED
                && e.plan().action() == Action.BULB_BIRTH && instance.equals(e.plan().targetInstance()));
    }
    /** A bound maggot may be consumed for only one successful/uncertain cocoon. */
    public boolean hasConsumedBulbBuilder(UUID member) {
        Objects.requireNonNull(member);
        return consumedBulbBuilders.contains(member);
    }
    public List<Entry> snapshot() { return List.copyOf(entries.values()); }
    public Result begin(Plan plan, TreasuryLedger ledger) {
        Objects.requireNonNull(plan); Objects.requireNonNull(ledger);
        Entry old = entries.get(plan.transaction());
        if (old != null) return old.plan().equals(plan) && old.state() == State.HELD ? Result.ALREADY_APPLIED : Result.CONFLICT;
        // Bulb birth pays for one or two children in one operation; heart larva has a bounded config quote.
        boolean validCost = plan.action() == Action.HEART_LARVA ? plan.cost() >= 1 && plan.cost() <= 1000
                : plan.action() == Action.BULB_BIRTH ? plan.cost() == 25 || plan.cost() == 50
                : plan.cost() == plan.action().price();
        if (!validCost || overlaps(plan) || plan.action() == Action.BULB_BIRTH && hasConsumedBulb(plan.targetInstance())
                || plan.action() == Action.BUILD_BULB && hasConsumedBulbBuilder(plan.sourceInstance())) return Result.CONFLICT;
        if (!ledger.contains(plan.hive())) return Result.UNKNOWN_HIVE;
        if (ledger.hold(plan.transaction()) != null) return Result.CONFLICT;
        if (plan.cost() != 0 && !ledger.tryReserve(plan.hive(), plan.transaction(), plan.cost(), plan.action().priority())) return Result.NO_FUNDS;
        entries.put(plan.transaction(), new Entry(plan, State.HELD));
        heldCounts.merge(plan.hive(), 1, Integer::sum);
        heldActionCounts.merge(new HeldAction(plan.hive(), plan.action()), 1, Integer::sum);
        indexRib(plan);
        if (plan.action() == Action.BUILD_BULB) consumedBulbBuilders.add(plan.sourceInstance());
        for (long position : positions(plan)) heldPositions.put(position, plan.transaction());
        if (plan.action() == Action.SEED_FLESH || plan.action() == Action.SEED_BUFFER || (plan.action() == Action.HEART_SEED_BUFFER || plan.action() == Action.HEART_SEED_FLESH)) heldSeedPositions.add(plan.targetPosition());
        if (veinFace(plan.action()) != null) {
            heldVeinPositions.add(plan.targetPosition()); heldVeinCounts.merge(plan.hive(), 1, Integer::sum);
        }
        if (absorbFace(plan.action()) != null) heldAbsorptionCounts.merge(plan.hive(), 1, Integer::sum);
        if (reinfectFace(plan.action()) != null) heldReinfectionCounts.merge(plan.hive(), 1, Integer::sum);
        return Result.APPLIED;
    }
    public Result settle(UUID tx, Evidence evidence, TreasuryLedger ledger) {
        Objects.requireNonNull(tx); Objects.requireNonNull(evidence); Objects.requireNonNull(ledger);
        Entry current = entries.get(tx); if (current == null) return Result.NO_TRANSACTION;
        if (evidence == Evidence.UNKNOWN) return Result.DEFER;
        State target = evidence == Evidence.SUCCEEDED ? State.COMMITTED : State.REFUNDED;
        if (current.state() == target) return Result.ALREADY_APPLIED;
        if (current.state() != State.HELD || !matchingHold(ledger, current.plan())) return Result.CONFLICT;
        if (current.plan().cost() != 0) {
            boolean done = target == State.COMMITTED ? ledger.commit(tx) : ledger.refund(tx);
            if (!done) throw new IllegalStateException("lost action hold");
        }
        entries.put(tx, new Entry(current.plan(), target));
        heldCounts.compute(current.plan().hive(), (hive, count) -> count == 1 ? null : count - 1);
        heldActionCounts.compute(new HeldAction(current.plan().hive(), current.plan().action()),
                (key, count) -> count == 1 ? null : count - 1);
        if (target == State.REFUNDED && current.plan().action() == Action.BUILD_BULB)
            consumedBulbBuilders.remove(current.plan().sourceInstance());
        for (long position : positions(current.plan())) heldPositions.remove(position);
        if (current.plan().action() == Action.SEED_FLESH || current.plan().action() == Action.SEED_BUFFER || (current.plan().action() == Action.HEART_SEED_BUFFER || current.plan().action() == Action.HEART_SEED_FLESH)) heldSeedPositions.remove(current.plan().targetPosition());
        if (veinFace(current.plan().action()) != null) {
            heldVeinPositions.remove(current.plan().targetPosition());
            heldVeinCounts.compute(current.plan().hive(), (hive, count) -> count == 1 ? null : count - 1);
        }
        if (absorbFace(current.plan().action()) != null)
            heldAbsorptionCounts.compute(current.plan().hive(), (hive, count) -> count == 1 ? null : count - 1);
        if (reinfectFace(current.plan().action()) != null)
            heldReinfectionCounts.compute(current.plan().hive(), (hive, count) -> count == 1 ? null : count - 1);
        return Result.APPLIED;
    }
    private static boolean matchingHold(TreasuryLedger ledger, Plan p) {
        var h = ledger.hold(p.transaction());
        return p.cost() == 0 ? freeGrowth(p.action()) && h == null
                : h != null && h.hive().equals(p.hive()) && h.amount() == p.cost();
    }
    public static HiveSpendJournal restore(List<Entry> entries, TreasuryLedger ledger) {
        Objects.requireNonNull(entries); Objects.requireNonNull(ledger);
        HiveSpendJournal result = new HiveSpendJournal();
        for (Entry e : entries) {
            Objects.requireNonNull(e); var p = e.plan();
            if (!ledger.contains(p.hive()) || result.contains(p.transaction())
                    || (sourceAwareVein(p.action()) || absorbFace(p.action()) != null) && !validGrowthReceipt(p.action(), p.cost())
                    || p.action() == Action.BULB_BIRTH && (p.cost() != 25 && p.cost() != 50
                        || e.state() != State.REFUNDED && result.hasConsumedBulb(p.targetInstance()))
                    || p.action() == Action.BUILD_BULB && e.state() != State.REFUNDED && result.hasConsumedBulbBuilder(p.sourceInstance())
                    || e.state() == State.HELD && result.overlaps(p))
                throw new IllegalArgumentException("invalid spend identity or conflicting target");
            if (e.state() == State.HELD ? !matchingHold(ledger, p) : ledger.hold(p.transaction()) != null)
                throw new IllegalArgumentException("invalid spend hold");
            result.entries.put(p.transaction(), e);
            result.indexRib(p);
            if (p.action() == Action.BUILD_BULB && e.state() != State.REFUNDED)
                result.consumedBulbBuilders.add(p.sourceInstance());
            if (e.state() == State.HELD) {
                result.heldCounts.merge(p.hive(), 1, Integer::sum);
                result.heldActionCounts.merge(new HeldAction(p.hive(), p.action()), 1, Integer::sum);
                for (long position : positions(p)) result.heldPositions.put(position, p.transaction());
            }
            if (e.state() == State.HELD && (p.action() == Action.SEED_FLESH || p.action() == Action.SEED_BUFFER || (p.action() == Action.HEART_SEED_BUFFER || p.action() == Action.HEART_SEED_FLESH))) result.heldSeedPositions.add(p.targetPosition());
            if (e.state() == State.HELD && veinFace(p.action()) != null) {
                result.heldVeinPositions.add(p.targetPosition()); result.heldVeinCounts.merge(p.hive(), 1, Integer::sum);
            }
            if (e.state() == State.HELD && absorbFace(p.action()) != null) result.heldAbsorptionCounts.merge(p.hive(), 1, Integer::sum);
            if (e.state() == State.HELD && reinfectFace(p.action()) != null) result.heldReinfectionCounts.merge(p.hive(), 1, Integer::sum);
        }
        return result;
    }
}
