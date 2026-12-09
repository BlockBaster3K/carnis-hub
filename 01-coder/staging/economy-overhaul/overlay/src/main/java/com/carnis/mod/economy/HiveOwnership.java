package com.carnis.mod.economy;

import java.util.ArrayList;
import java.util.Collection;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.UUID;

/**
 * Stable identities only; callers must prove physical existence at creation/removal.
 * A missing/unloaded chunk is NOT proof of removal. Server-thread only.
 * This staging registry is deliberately not connected to live events yet.
 */
public final class HiveOwnership {
    public enum BlockKind { HEART, ORGAN, FOCUS, DIGESTIVE_ORGAN, FLUID_BASIN, EYE, PILLAR, DOME, SPIRE, WHIP, BLOOMER, SYNAPTIC_PYLON, RIB }
    public enum EntityKind { NEXUS, MEMBER }
    public enum Resolution { UNIQUE, NONE, AMBIGUOUS, INCOMPLETE }
    public record BlockBinding(long position, UUID instance, UUID hive, BlockKind kind) { }
    public record EntityBinding(UUID entity, UUID hive, EntityKind kind) { }
    public record Claim(Resolution resolution, UUID hive) {
        public Claim {
            Objects.requireNonNull(resolution);
            if ((resolution == Resolution.UNIQUE) != (hive != null))
                throw new IllegalArgumentException("only a unique resolution may name a hive");
        }
    }
    public record Snapshot(List<UUID> hives, List<BlockBinding> blocks, List<EntityBinding> entities) {
        public Snapshot { hives = List.copyOf(hives); blocks = List.copyOf(blocks); entities = List.copyOf(entities); }
    }
    private final Set<UUID> hives = new HashSet<>();
    private final Map<Long, BlockBinding> blocks = new HashMap<>();
    private final Map<UUID, Long> blockInstances = new HashMap<>();
    // Rebuilt from authoritative bindings on restore; never persisted separately.
    private final Map<UUID, Set<Long>> hearts = new HashMap<>();
    private final Map<UUID, EntityBinding> entities = new HashMap<>();

    /** Hives persist even when all known centers are unloaded or destroyed. */
    public boolean createHive(UUID hive) { return hives.add(Objects.requireNonNull(hive)); }
    public boolean hasHive(UUID hive) { return hives.contains(Objects.requireNonNull(hive)); }
    public BlockBinding block(long position) { return blocks.get(position); }
    public List<Long> heartPositions(UUID hive) {
        Set<Long> positions = hearts.get(Objects.requireNonNull(hive));
        return positions == null ? List.of() : List.copyOf(positions);
    }
    public EntityBinding entity(UUID id) { return entities.get(Objects.requireNonNull(id)); }
    boolean instanceUsed(UUID id) { Objects.requireNonNull(id); return blockInstances.containsKey(id) || entities.containsKey(id); }

    /** Idempotent for the identical instance; never reassign a coordinate on proximity alone. */
    public boolean bindBlock(long position, UUID instance, UUID hive, BlockKind kind) {
        Objects.requireNonNull(instance); requireHive(hive); Objects.requireNonNull(kind);
        BlockBinding next = new BlockBinding(position, instance, hive, kind);
        BlockBinding current = blocks.get(position);
        if (current != null) return current.equals(next);
        if (blockInstances.containsKey(instance) || entities.containsKey(instance)) return false;
        blocks.put(position, next); blockInstances.put(instance, position);
        if (kind == BlockKind.HEART) hearts.computeIfAbsent(hive, ignored -> new HashSet<>()).add(position);
        return true;
    }
    /** Guard against a delayed removal event for a previous block at the same coordinate. */
    public boolean removeBlock(long position, UUID expectedInstance) {
        Objects.requireNonNull(expectedInstance);
        BlockBinding current = blocks.get(position);
        if (current == null || !current.instance().equals(expectedInstance)) return false;
        blocks.remove(position); blockInstances.remove(expectedInstance);
        if (current.kind() == BlockKind.HEART) {
            Set<Long> positions = hearts.get(current.hive());
            if (positions != null) { positions.remove(position); if (positions.isEmpty()) hearts.remove(current.hive()); }
        }
        return true;
    }
    public boolean bindEntity(UUID entity, UUID hive, EntityKind kind) {
        Objects.requireNonNull(entity); requireHive(hive); Objects.requireNonNull(kind);
        EntityBinding next = new EntityBinding(entity, hive, kind);
        EntityBinding current = entities.get(entity);
        if (current != null) return current.equals(next);
        if (blockInstances.containsKey(entity)) return false;
        entities.put(entity, next); return true;
    }
    /** Only call on confirmed removal, not on chunk/entity unload. */
    public boolean removeEntity(UUID entity, UUID expectedHive) {
        Objects.requireNonNull(entity); Objects.requireNonNull(expectedHive);
        EntityBinding current = entities.get(entity);
        if (current == null || !current.hive().equals(expectedHive)) return false;
        entities.remove(entity); return true;
    }

    /** Pure preflight; caller must also reserve positions/IDs during a prepared promotion. */
    boolean canPromote(HivePromotionJournal.Plan p) {
        Objects.requireNonNull(p);
        BlockBinding parent = blocks.get(p.parentPosition());
        if (parent == null || !parent.instance().equals(p.parentInstance())
                || !parent.hive().equals(p.hive()) || parent.kind() != BlockKind.HEART) return false;
        if (blocks.containsKey(p.firstPosition()) || blocks.containsKey(p.secondPosition())) return false;
        if (blockInstances.containsKey(p.firstInstance()) || blockInstances.containsKey(p.secondInstance())
                || blockInstances.containsKey(p.nexus()) || entities.containsKey(p.firstInstance())
                || entities.containsKey(p.secondInstance()) || entities.containsKey(p.nexus())) return false;
        return true;
    }
    /** Caller has checked preflight and holds an exclusive pending claim. */
    void promote(HivePromotionJournal.Plan p) {
        if (!canPromote(p)) throw new IllegalStateException("promotion ownership conflict");
        if (!removeBlock(p.parentPosition(), p.parentInstance())
                || !bindBlock(p.firstPosition(), p.firstInstance(), p.hive(), BlockKind.HEART)
                || !bindBlock(p.secondPosition(), p.secondInstance(), p.hive(), BlockKind.HEART)
                || !bindEntity(p.nexus(), p.hive(), EntityKind.NEXUS))
            throw new IllegalStateException("unexpected promotion mutation failure");
    }

    /**
     * Caller supplies authoritative candidate hive IDs. Distinct candidates from
     * the same hive are not ambiguous. If enumeration may omit unloaded or
     * unindexed centers, a unique or absent candidate is INCOMPLETE, never guessed.
     */
    public Claim resolve(Collection<UUID> candidates, boolean complete) {
        Objects.requireNonNull(candidates);
        Set<UUID> unique = new HashSet<>();
        for (UUID id : candidates) { requireHive(id); unique.add(id); }
        if (unique.size() > 1) return new Claim(Resolution.AMBIGUOUS, null);
        if (!complete) return new Claim(Resolution.INCOMPLETE, null);
        if (unique.isEmpty()) return new Claim(Resolution.NONE, null);
        return new Claim(Resolution.UNIQUE, unique.iterator().next());
    }
    public Snapshot snapshot() {
        return new Snapshot(new ArrayList<>(hives), new ArrayList<>(blocks.values()), new ArrayList<>(entities.values()));
    }
    public static HiveOwnership restore(Snapshot s) {
        Objects.requireNonNull(s);
        HiveOwnership result = new HiveOwnership();
        for (UUID id : s.hives()) if (!result.createHive(id)) throw new IllegalArgumentException("duplicate hive");
        for (BlockBinding b : s.blocks()) {
            Objects.requireNonNull(b);
            if (result.block(b.position()) != null || !result.bindBlock(b.position(), b.instance(), b.hive(), b.kind()))
                throw new IllegalArgumentException("duplicate or conflicting block binding");
        }
        for (EntityBinding e : s.entities()) {
            Objects.requireNonNull(e);
            if (result.entity(e.entity()) != null || !result.bindEntity(e.entity(), e.hive(), e.kind()))
                throw new IllegalArgumentException("duplicate or conflicting entity binding");
        }
        return result;
    }
    private void requireHive(UUID id) {
        Objects.requireNonNull(id);
        if (!hives.contains(id)) throw new IllegalArgumentException("unknown hive: " + id);
    }
}
