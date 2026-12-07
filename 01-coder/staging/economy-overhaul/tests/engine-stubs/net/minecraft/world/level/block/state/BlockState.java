package net.minecraft.world.level.block.state;
public final class BlockState {
    public boolean heart, solid, survives=true, testHanging, testHasBlockEntity, testWaterlogged;
    public net.minecraft.world.level.material.FluidState getFluidState() { return new net.minecraft.world.level.material.FluidState(testWaterlogged); }
    public boolean getValue(com.carnis.mod.block.FleshBulbBlock.BoolProperty property) { return testHanging; }
    public BlockState setValue(com.carnis.mod.block.FleshBulbBlock.BoolProperty property, boolean value) { testHanging=value; return this; }
    public net.minecraft.world.level.block.state.properties.DoubleBlockHalf testHalf=net.minecraft.world.level.block.state.properties.DoubleBlockHalf.LOWER;
    public net.minecraft.world.level.block.state.properties.DoubleBlockHalf getValue(net.minecraft.world.level.block.DoublePlantBlock.HalfProperty p) { return testHalf; }
    public boolean canSurvive(net.minecraft.server.level.ServerLevel l, net.minecraft.core.BlockPos p) { return survives; }
    public int testTier=1;
    public BlockState setValue(Object p,int tier){testTier=tier;return this;} public float getDestroySpeed(net.minecraft.server.level.ServerLevel l,net.minecraft.core.BlockPos p){return 1.0f;}
    public Object type;
    public net.minecraft.core.Direction testFace;
    public com.carnis.mod.block.SynapticPylonBlock.Part pylonPart = com.carnis.mod.block.SynapticPylonBlock.Part.BASE;
    public BlockState setValue(Object property, com.carnis.mod.block.SynapticPylonBlock.Part part) { pylonPart=part; return this; }
    public com.carnis.mod.block.SynapticPylonBlock.Part getValue(Object property) { return pylonPart; }
    public boolean hasBlockEntity() { return testHasBlockEntity || type == com.carnis.mod.init.ModBlocks.RIB_BARRICADE.get() || type == com.carnis.mod.init.ModBlocks.NEURAL_MOSS.get() || type == com.carnis.mod.init.ModBlocks.SYNAPTIC_PYLON.get() || type == com.carnis.mod.init.ModBlocks.LIVING_FLESH.get() || type == com.carnis.mod.init.ModBlocks.FLESH_VEINS.get() || com.carnis.mod.economy.TissueBufferEconomy.kind(this) != null || type == com.carnis.mod.init.ModBlocks.SPORE_SPROUT.get() || type == com.carnis.mod.init.ModBlocks.SPORE_BLOOMER.get(); }
    public boolean isFaceSturdy(net.minecraft.server.level.ServerLevel level, net.minecraft.core.BlockPos pos, net.minecraft.core.Direction face) { return solid; }
    public boolean isSolidRender(net.minecraft.server.level.ServerLevel level, net.minecraft.core.BlockPos pos) { return solid || com.carnis.mod.economy.ReinfectBufferEconomy.kind(this) != null || com.carnis.mod.economy.TissueBufferEconomy.kind(this) != null; }
    public boolean canBeReplaced() { return isAir(); }
    public boolean isAir() { return (type == null || type == net.minecraft.world.level.block.Blocks.AIR) && !heart; }
    public Object getBlock() { return type; }
    public boolean is(Object block) { return type != null ? type == block : heart; }
}
