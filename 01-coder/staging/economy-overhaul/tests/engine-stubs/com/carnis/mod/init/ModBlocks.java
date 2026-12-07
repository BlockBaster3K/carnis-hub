package com.carnis.mod.init;
public final class ModBlocks {
    public static final Entry PULSING_HEART = new Entry();
    public static final Entry BIOMASS_REMAINS = new Entry();
    public static final Entry ACID_FLESH = new Entry(), CHARRED_FLESH = new Entry(), TAINTED_SLUDGE = new Entry();
    public static final Entry GASTRIC_BASIN_ANCHOR = new Entry();
    public static final Entry HIVE_EYE = new Entry();
    public static final Entry STOMACH_POOL = new Entry();
    public static final Entry FLESH_BULB = new Entry();
    public static final Entry ABYSSAL_MAW = new Entry();
    public static final Entry LIVING_FLESH = new Entry(), OSSIFIED_FLESH = new Entry(), FIREPROOF_FLESH = new Entry();
    public static final Entry SPIRE_FLESH = new Entry();
    public static final Entry SINEW_SPIKES = new Entry();
    public static final Entry RIB_BARRICADE = new Entry();
    public static final Entry NEURAL_MOSS = new Entry();
    public static final Entry SYNAPTIC_PYLON = new Entry();
    public static final Entry SPORE_SPROUT = new Entry();
    public static final Entry SPORE_BLOOMER = new Entry();
    public static final Entry THORN_WHIP = new Entry();
    public static final Entry THORN_WHIP_TIP = new Entry();
    public static final Entry SENTINEL_SPIRE = new Entry();
    public static final Entry NERVE_PILLAR = new Entry();
    public static final Entry NERVE_DOME_CORE = new Entry();
    public static final Entry NERVE_DOME_SHELL = new Entry();
    public static final Entry FLESH_VEINS = new Entry();
    public static final Entry VEINED_SOIL = new Entry(), CALCIFIED_STONE = new Entry(), POROUS_BONE_BLOCK = new Entry(), NECROTIC_LOG = new Entry(), SPORE_MEMBRANE_LEAVES = new Entry();
    public static final Entry ALL_SEEING_EYE = new Entry();
    public static final class Entry extends net.minecraft.world.level.block.Block {
        public net.minecraft.world.level.block.state.BlockState getStateForPlacement(net.minecraft.world.level.block.state.BlockState base, net.minecraft.server.level.ServerLevel level,net.minecraft.core.BlockPos pos,net.minecraft.core.Direction face){var s=defaultBlockState();s.testFace=face;return s;}
        public Entry get() { return this; }
        public net.minecraft.world.level.block.state.BlockState defaultBlockState() {
            var state = new net.minecraft.world.level.block.state.BlockState(); state.type = this; return state;
        }
    }
}
