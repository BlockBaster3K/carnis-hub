package com.carnis.mod.gametest;

import com.carnis.mod.compat.SmartBrainLibBridge;
import com.carnis.mod.compat.sbl.SmartBrainIntegration;
import com.carnis.mod.init.ModEntities;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.level.block.Blocks;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/** Regression for spawning and ticking both optional-SBL entities. */
@GameTestHolder("carnis")
@PrefixGameTestTemplate(false)
public final class SmartBrainRegressionTests {
    private SmartBrainRegressionTests() { }

    @GameTest(template = "empty3x3x3", timeoutTicks = 120)
    public static void amalgamSpawnDoesNotReadUnregisteredMemory(GameTestHelper helper) {
        assertExpectedSbl(helper);
        floor(helper);
        var mob = helper.spawn(ModEntities.FLESH_AMALGAM.get(), 1, 1, 1);
        mob.setNoGravity(true);
        // In the reported 4.6.4 configuration the bridge/mixin is inactive,
        // so this must safely return false, including when SBL is installed.
        if (!mob.getBrain().checkMemory(net.minecraft.world.entity.ai.memory.MemoryModuleType.ATTACK_TARGET,
                net.minecraft.world.entity.ai.memory.MemoryStatus.REGISTERED)
                && SmartBrainIntegration.isActive(mob)) {
            helper.fail("Unregistered attack memory cannot activate the SBL brain");
        }
        helper.runAfterDelay(60, () -> {
            if (!mob.isAlive() || mob.tickCount < 40) helper.fail("Amalgam failed to survive and tick");
            helper.succeed();
        });
    }

    @GameTest(template = "empty3x3x3", timeoutTicks = 120)
    public static void sentinelSpawnDoesNotDisableVanillaFallback(GameTestHelper helper) {
        assertExpectedSbl(helper);
        floor(helper);
        var mob = helper.spawn(ModEntities.HIVE_SENTINEL.get(), 1, 1, 1);
        helper.runAfterDelay(60, () -> {
            if (!mob.isAlive() || mob.tickCount < 40) helper.fail("Sentinel failed to survive and tick");
            helper.succeed();
        });
    }

    private static void assertExpectedSbl(GameTestHelper helper) {
        boolean expected = Boolean.getBoolean("carnis.testExpectedSbl");
        if (SmartBrainLibBridge.isSblLoaded() != expected) {
            helper.fail("Unexpected SmartBrainLib presence; expected " + expected);
        }
    }

    private static void floor(GameTestHelper helper) {
        for (int x = 0; x < 3; x++) for (int z = 0; z < 3; z++) helper.setBlock(x, 0, z, Blocks.STONE);
    }
}
