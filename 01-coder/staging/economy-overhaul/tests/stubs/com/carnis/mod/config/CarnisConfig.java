package com.carnis.mod.config;
public final class CarnisConfig {
    public static final Server SERVER = new Server();
    public static final class Server { public final Value abyssalMawBiomassMultiplier = new Value(); public final IntValue basinSkystalkerCap = new IntValue(); public final IntValue growthSuppressionStrength = new IntValue(); }
    public static final class IntValue { public int value = 2; public Integer get() { return value; } }
    public static final class Value { public double value = 2; public Double get() { return value; } }
}
