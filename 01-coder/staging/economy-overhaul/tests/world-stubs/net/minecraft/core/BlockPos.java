package net.minecraft.core;
public record BlockPos(int x) { public BlockPos immutable() { return this; } }
