package com.carnis.mod.client;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.level.ChunkEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import java.util.ArrayDeque;
import java.util.Queue;

/** Lazily create client-only render markers for blocks saved before they had block entities. */
@Mod.EventBusSubscriber(modid = CarnisMod.MOD_ID, value = Dist.CLIENT, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class GlowChunkMigration {
    private record Section(ClientLevel level, LevelChunk chunk, int index) { }
    private static final Queue<Section> PENDING = new ArrayDeque<>();
    private static ClientLevel activeLevel;
    private GlowChunkMigration() { }

    private static boolean needsMarker(BlockState state) {
        return state.is(ModBlocks.CHARRED_FLESH.get()) || state.is(ModBlocks.HIVE_MEMBRANE.get())
                || state.is(ModBlocks.CALCIFIED_STONE.get()) || state.is(ModBlocks.POROUS_BONE_BLOCK.get())
                || state.is(ModBlocks.VEINED_SOIL.get()) || state.is(ModBlocks.NECROTIC_LOG.get())
                || state.is(ModBlocks.SPORE_MEMBRANE_LEAVES.get());
    }

    @SubscribeEvent public static void onLoad(ChunkEvent.Load event) {
        if (!(event.getLevel() instanceof ClientLevel level) || !(event.getChunk() instanceof LevelChunk chunk)) return;
        if (activeLevel != level) { PENDING.clear(); activeLevel = level; }
        var sections = chunk.getSections();
        for (int i = 0; i < sections.length; i++) {
            if (!sections[i].hasOnlyAir() && sections[i].maybeHas(GlowChunkMigration::needsMarker))
                PENDING.add(new Section(level, chunk, i));
        }
    }

    @SubscribeEvent public static void tick(TickEvent.ClientTickEvent event) {
        if (event.phase != TickEvent.Phase.END) return;
        Minecraft mc = Minecraft.getInstance();
        if (mc.level != activeLevel) { PENDING.clear(); activeLevel = mc.level; return; }
        Section work = PENDING.poll();
        if (work == null) return;
        LevelChunk chunk = work.chunk();
        var cp = chunk.getPos();
        if (work.level().getChunkSource().getChunkNow(cp.x, cp.z) != chunk) return;
        var section = chunk.getSection(work.index());
        if (section.hasOnlyAir() || !section.maybeHas(GlowChunkMigration::needsMarker)) return;
        int baseY = work.level().getSectionYFromSectionIndex(work.index()) * 16;
        boolean changed = false;
        for (int y = 0; y < 16; y++) for (int z = 0; z < 16; z++) for (int x = 0; x < 16; x++) {
            if (!needsMarker(section.getBlockState(x, y, z))) continue;
            BlockPos pos = new BlockPos((cp.x << 4) + x, baseY + y, (cp.z << 4) + z);
            if (chunk.getBlockEntities().containsKey(pos)) continue;
            if (chunk.getBlockEntity(pos, LevelChunk.EntityCreationType.IMMEDIATE) != null) changed = true;
        }
        if (changed) mc.levelRenderer.setSectionDirty(cp.x, baseY >> 4, cp.z);
    }
}
