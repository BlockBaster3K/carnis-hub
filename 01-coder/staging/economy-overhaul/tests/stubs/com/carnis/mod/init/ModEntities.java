package com.carnis.mod.init;
public final class ModEntities {
    public static final MaggotHolder BIOMASS_MAGGOT = new MaggotHolder();
    public static final class MaggotHolder { public MaggotFactory get() { return new MaggotFactory(); } }
    public static final class MaggotFactory { public com.carnis.mod.entity.BiomassMaggotEntity create(net.minecraft.server.level.ServerLevel level) { return new com.carnis.mod.entity.BiomassMaggotEntity(); } }
    public static final Holder SKYSTALKER = new Holder();
    public static final class Holder { public Factory get() { return new Factory(); } }
    public static final class Factory { public com.carnis.mod.entity.CarnisSkystalkerEntity create(net.minecraft.server.level.ServerLevel level) { return new com.carnis.mod.entity.CarnisSkystalkerEntity(); } }
}
