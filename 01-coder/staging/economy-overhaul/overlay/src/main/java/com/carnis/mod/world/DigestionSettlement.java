package com.carnis.mod.world;

import com.carnis.mod.block.NeuralMossBlock;
import com.carnis.mod.block.entity.StomachPoolBlockEntity;
import com.carnis.mod.economy.BasinEconomy;
import com.carnis.mod.economy.PreyClassifier;
import com.carnis.mod.economy.PreyYieldPolicy;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.Pose;
import java.util.UUID;

/** Pool/maw settlement using the organ's explicit owner, not a nearby hive. */
public final class DigestionSettlement {
    private static final String DISSOLVING = "carnis:pool_dissolving";
    private static final String UNTIL = "carnis:pool_dissolving_until";
    private static final String POOL_AWARDED = "carnis:pool_biomass_awarded";
    private static final String MAW_AWARDED = "carnis:maw_biomass_awarded";
    private static final String SHARED_AWARDED = "carnis:digestion_biomass_awarded";
    private static final int DISSOLVING_TICKS = 100;
    /** In-memory ticket scoped to the marked victim, source object and server level. */
    public static final class Target {
        private final BlockPos organ;
        private final UUID hive, instance, preyId;
        private final LivingEntity prey;
        private final StomachPoolBlockEntity source;
        private final ServerLevel level;
        private Target(BlockPos organ, UUID hive, UUID instance, LivingEntity prey,
                       StomachPoolBlockEntity source, ServerLevel level) {
            this.organ = organ; this.hive = hive; this.instance = instance;
            this.prey = prey; this.preyId = prey.getUUID(); this.source = source; this.level = level;
        }
        public UUID hive() { return hive; }
    }
    private DigestionSettlement() { }

    /** Mark before damage so drop handling sees the flag. */
    public static Target mark(ServerLevel server, BlockPos organ, LivingEntity prey) {
        if (server == null || organ == null || !(prey instanceof Mob) || NeuralMossBlock.isHive(prey)
                || !prey.isAlive() || prey.isRemoved() || prey.level() != server
                || server.getEntity(prey.getUUID()) != prey) return null;
        var binding = BasinEconomy.binding(server, organ);
        if (binding == null || binding.kind() != com.carnis.mod.economy.HiveOwnership.BlockKind.DIGESTIVE_ORGAN
                || !(server.getBlockEntity(organ) instanceof StomachPoolBlockEntity source)
                || PreyClassifier.classify(prey).size() == null) return null;
        Target target = new Target(organ.immutable(), binding.hive(), binding.instance(), prey, source, server);
        prey.getPersistentData().putBoolean(DISSOLVING, true);
        prey.getPersistentData().putLong(UNTIL, server.getGameTime() + DISSOLVING_TICKS);
        return target;
    }
    /** Called after hurt returns; rejected or cancelled deaths are not credited. */
    public static boolean complete(ServerLevel server, LivingEntity prey, Target target, boolean maw) {
        if (target == null || prey == null || target.level != server || target.prey != prey
                || !target.preyId.equals(prey.getUUID())) return false;
        if (prey.getPose() != Pose.DYING) {
            prey.getPersistentData().remove(DISSOLVING);
            prey.getPersistentData().remove(UNTIL);
        }
        if (!(prey instanceof Mob) || NeuralMossBlock.isHive(prey) || target == null
                || prey.isAlive() || !prey.isDeadOrDying() || prey.isRemoved() || prey.getPose() != Pose.DYING
                || prey.level() != server || server.getEntity(target.preyId) != prey) return false;
        var tag = prey.getPersistentData();
        if (tag.getBoolean(SHARED_AWARDED) || tag.getBoolean(POOL_AWARDED) || tag.getBoolean(MAW_AWARDED)) return false;
        if (target.hive == null || target.instance == null
                || server.getBlockEntity(target.organ) != target.source) return false;
        var binding = BasinEconomy.binding(server, target.organ);
        if (binding == null || binding.kind() != com.carnis.mod.economy.HiveOwnership.BlockKind.DIGESTIVE_ORGAN
                || !target.hive.equals(binding.hive()) || !target.instance.equals(binding.instance())) return false;
        if (!BasinEconomy.consumePrey(server, target.organ, prey,
                maw ? PreyYieldPolicy.Method.MAW : PreyYieldPolicy.Method.POOL)) return false;
        tag.putBoolean(maw ? MAW_AWARDED : POOL_AWARDED, true);
        tag.putBoolean(SHARED_AWARDED, true);
        return true;
    }
}
