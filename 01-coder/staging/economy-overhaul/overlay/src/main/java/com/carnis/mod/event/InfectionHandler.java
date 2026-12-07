package com.carnis.mod.event;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.entity.InfectedSlimeBaseEntity;
import com.carnis.mod.entity.InfectedVariant;
import com.carnis.mod.entity.InfectedZombieEntity;
import com.carnis.mod.entity.InfectedSkeletonEntity;
import com.carnis.mod.entity.InfectedCreeperEntity;
import com.carnis.mod.entity.InfectedSpiderEntity;
import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.init.ModEffects;
import com.carnis.mod.init.ModEntities;
import com.carnis.mod.init.ModParticles;
import com.carnis.mod.init.ModSounds;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.event.ForgeEventFactory;
import net.minecraftforge.event.entity.living.LivingDeathEvent;
import net.minecraftforge.event.entity.living.LivingEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import java.util.UUID;

@Mod.EventBusSubscriber(modid = CarnisMod.MOD_ID, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class InfectionHandler {
    public static final String STAGE = "carnis:infection_stage";
    public static final String TIMER = "carnis:infection_timer";
    /** Метка «моб был заражён щупальцем» — по ней при смерти рождаются личинки. */
    public static final String TENDRIL_INFECTED = "carnis:tendril_infected";
    /**
     * Метка «моб заразился от долгого пребывания на блоках улья» (2026-11-29).
     * Тот же инкубационный путь, что у щупальца, но при смерти не рождает
     * личинок — только останки (по решению заказчика).
     */
    public static final String ENVIRONMENT_INFECTED = "carnis:environment_infection";
    private static final UUID SLOW_ID = UUID.fromString("36782739-7a30-44e0-a1e2-d40ac9fa072c");
    private static final AttributeModifier SLOW = new AttributeModifier(SLOW_ID, "Carnis incubation", -0.20D,
            AttributeModifier.Operation.MULTIPLY_TOTAL);
    private InfectionHandler() { }

    public static boolean isInfected(LivingEntity host) { return host.getPersistentData().getInt(STAGE) > 0; }

    public static void begin(LivingEntity host) {
        if (host.level().isClientSide || !IncubationEvents.isEligible(host)) return;
        host.getPersistentData().putInt(STAGE, 1);
        host.getPersistentData().putInt(TIMER, 0);
        host.getPersistentData().putBoolean(TENDRIL_INFECTED, true);
        syncMarker(host, 1);
    }

    /**
     * Заражение от долгого стояния на блоках улья (2026-11-29).
     *
     * <p>Отличается от {@link #begin} только отсутствием метки {@link #TENDRIL_INFECTED}:
     * все стадии инкубации, разрыв (rupture) и исход идут тем же путём, что и у
     * щупальца, но при смерти личинки не рождаются — остаются только останки
     * (RemainsEvents читает метку). Начинается только для носителей, которых
     * вообще можно инкубировать, и для не-карнисовых мобов в принципе
     * ({@link IncubationEvents#isEnvironmentEligible}).
     */
    public static void beginEnvironment(LivingEntity host) {
        if (host.level().isClientSide || !IncubationEvents.isEnvironmentEligible(host)) return;
        if (isInfected(host)) return;
        host.getPersistentData().putInt(STAGE, 1);
        host.getPersistentData().putInt(TIMER, 0);
        host.getPersistentData().putBoolean(ENVIRONMENT_INFECTED, true);
        syncMarker(host, 1);
    }

    /** Viral dart starts stage two and advances incubation three ticks per loaded tick. */
    public static void beginAccelerated(LivingEntity host) {
        if (!(host.level() instanceof ServerLevel) || !IncubationEvents.supportsIncubation(host)
                || IncubationEvents.hasOwner(host)) return;
        CompoundTag tag = host.getPersistentData();
        if (tag.getInt(STAGE) < 2) {
            tag.putInt(STAGE, 2);
            tag.putInt(TIMER, 200);
            syncMarker(host, 2);
        }
        tag.putBoolean("carnis:accelerated_incubation", true);
    }

    @SubscribeEvent
    public static void onTick(LivingEvent.LivingTickEvent event) {
        LivingEntity host = event.getEntity();
        if (!(host.level() instanceof ServerLevel level) || !host.isAlive()) return;
        if (host instanceof Mob mob && DartTreatmentEvents.isMutating(mob)) return;
        CompoundTag tag = host.getPersistentData();
        int stage = tag.getInt(STAGE);
        // Never let an uncertain tendril handoff continue via unowned legacy growth/conversion.
        if (com.carnis.mod.economy.TendrilInoculation.unresolved(host)) return;
        if (stage < 1 || stage > 4
                || (!IncubationEvents.supportsIncubation(host) && !tag.getBoolean(ENVIRONMENT_INFECTED))) return;
        if (IncubationEvents.hasOwner(host)) {
            tag.remove(STAGE);
            tag.remove(TIMER);
            tag.remove("carnis:accelerated_incubation");
            tag.remove(ENVIRONMENT_INFECTED);
            host.removeEffect(ModEffects.INCUBATING.get());
            applySlow(host, false);
            return;
        }
        int timer = tag.getInt(TIMER) + (tag.getBoolean("carnis:accelerated_incubation") ? 3 : 1);
        tag.putInt(TIMER, timer);
        int next = timer >= 600 ? 4 : timer >= 500 ? 3 : timer >= 200 ? 2 : 1;
        if (next != stage) {
            tag.putInt(STAGE, next);
            stage = next;
            if (stage == 3) rupture(level, host);
            if (!host.isAlive()) return;
            if (stage < 4) syncMarker(host, stage);
        }
        applySlow(host, stage >= 2);
        if (stage < 4 && !host.hasEffect(ModEffects.INCUBATING.get())) syncMarker(host, stage);
        if (stage == 1 && timer % 35 == 0) {
            level.sendParticles(ModParticles.BIOMASS_SPARK.get(), host.getX(), host.getEyeY() - 0.1D, host.getZ(),
                    2, host.getBbWidth() * 0.22D, 0.08D, host.getBbWidth() * 0.22D, 0.01D);
        }
        if (stage == 1 && timer % 8 == 0) {
            host.setYHeadRot(host.getYHeadRot() + (level.random.nextBoolean() ? 2.0F : -2.0F));
        }
        if (stage == 4 && timer % 20 == 0) finish(level, host);
    }

    private static void syncMarker(LivingEntity host, int stage) {
        host.removeEffect(ModEffects.INCUBATING.get());
        host.addEffect(new MobEffectInstance(ModEffects.INCUBATING.get(), 700, stage - 1, false, false, false));
    }

    private static void applySlow(LivingEntity host, boolean active) {
        AttributeInstance movement = host.getAttribute(Attributes.MOVEMENT_SPEED);
        if (movement == null) return;
        if (active && !movement.hasModifier(SLOW)) movement.addTransientModifier(SLOW);
        else if (!active && movement.hasModifier(SLOW)) movement.removeModifier(SLOW_ID);
    }

    @SubscribeEvent
    public static void onDeath(LivingDeathEvent event) {
        if (!event.isCanceled() && event.getEntity().level() instanceof ServerLevel) applySlow(event.getEntity(), false);
    }

    private static void rupture(ServerLevel level, LivingEntity host) {
        level.playSound(null, host.blockPosition(), ModSounds.ACID_SPLASH.get(), SoundSource.HOSTILE, 1.0F, 1.0F);
        level.sendParticles(ModParticles.BIOMASS_SPARK.get(), host.getX(), host.getY(0.5D), host.getZ(),
                36, host.getBbWidth() * 0.4D, host.getBbHeight() * 0.3D, host.getBbWidth() * 0.4D, 0.10D);
        if (ForgeEventFactory.getMobGriefingEvent(level, host)) seedGround(level, host);
        host.hurt(level.damageSources().magic(), host.getMaxHealth() * 0.30F);
    }

    private static void seedGround(ServerLevel level, LivingEntity host) {
        var identity = com.carnis.mod.economy.HiveNodeIdentity.readEntity(host.getPersistentData(), host.getUUID());
        if (!identity.isValid()) return;
        boolean paid = identity.isBound();
        // Invalid or unregistered claimed owners must never fall through to the free legacy path.
        if (paid && com.carnis.mod.economy.HiveFocusGame.memberHive(level, host) == null) return;
        if (!paid && !com.carnis.mod.economy.LegacyMemberFence.allowed(level, host)) return;
        BlockPos center = host.blockPosition();
        for (int dx = -1; dx <= 1; dx++) for (int dz = -1; dz <= 1; dz++) {
            BlockPos ground = center.offset(dx, -1, dz);
            if (ground.distToCenterSqr(host.getX(), ground.getY() + 0.5D, host.getZ()) > 2.25D
                    || !level.hasChunkAt(ground) || level.isOutsideBuildHeight(ground)) continue;
            BlockState old = level.getBlockState(ground);
            if (!old.hasBlockEntity() && old.getFluidState().isEmpty() && old.getDestroySpeed(level, ground) >= 0
                    && old.isFaceSturdy(level, ground, Direction.UP)) {
                var mapped = com.carnis.mod.world.infection.InfestationMappings.blockOf(
                        com.carnis.mod.world.infection.InfestationMappings.familyOf(old));
                if (mapped == null || com.carnis.mod.world.infection.InfestationMappings.isBufferZone(old)) continue;
                BlockState replacement = mapped.defaultBlockState();
                if (paid) com.carnis.mod.economy.SeedBufferEconomy.seed(level, host, ground, old, replacement,
                        () -> old.equals(level.getBlockState(ground)) && mapped == com.carnis.mod.world.infection.InfestationMappings.blockOf(
                                com.carnis.mod.world.infection.InfestationMappings.familyOf(old)));
                else if (com.carnis.mod.economy.LegacyMemberFence.allowed(level, host)
                        && com.carnis.mod.economy.DestructionFence.allowed(level, ground)
                        && old.equals(level.getBlockState(ground)))
                    level.setBlockAndUpdate(ground, replacement);
            }
        }
        // Paid propagation of veins needs a separate, owner-aware multi-face protocol.
        if (paid) return;
        for (int dx = -1; dx <= 1; dx++) for (int dz = -1; dz <= 1; dz++) for (int dy = 0; dy <= 1; dy++) {
            BlockPos pos = center.offset(dx, dy, dz);
            if (pos.distToCenterSqr(host.getX(), host.getY() + 0.5D, host.getZ()) > 2.25D
                    || !level.hasChunkAt(pos) || level.isOutsideBuildHeight(pos)) continue;
            BlockState old = level.getBlockState(pos);
            if (!old.isAir() && !old.is(ModBlocks.FLESH_VEINS.get())) continue;
            BlockState result = old.isAir() ? Blocks.AIR.defaultBlockState() : old;
            for (Direction face : Direction.Plane.HORIZONTAL) {
                BlockPos wall = pos.relative(face);
                if (!level.hasChunkAt(wall) || level.isOutsideBuildHeight(wall)
                        || !level.getBlockState(wall).isFaceSturdy(level, wall, face.getOpposite())) continue;
                BlockState next = ModBlocks.FLESH_VEINS.get().getStateForPlacement(result, level, pos, face);
                if (next != null) result = next;
            }
            if (!result.equals(old) && com.carnis.mod.economy.LegacyMemberFence.allowed(level, host)
                    && com.carnis.mod.economy.DestructionFence.allowed(level, pos)
                    && old.equals(level.getBlockState(pos))) level.setBlockAndUpdate(pos, result);
        }
    }

    private static void finish(ServerLevel level, LivingEntity host) {
        if (!IncubationEvents.isHostileHost(host)) {
            if (IncubationEvents.isNewAnimalHost(host)) {
                level.sendParticles(ParticleTypes.ITEM_SLIME, host.getX(), host.getY(0.5D), host.getZ(),
                        20, host.getBbWidth() * 0.3D, host.getBbHeight() * 0.25D, host.getBbWidth() * 0.3D, 0.08D);
                host.hurt(level.damageSources().magic(), 1000.0F);
            } else {
                host.hurt(level.damageSources().magic(), Float.MAX_VALUE);
            }
            return;
        }
        Mob converted = createInfectedConversion(level, host);
        if (converted == null) return;
        // Conversion creates entities directly and does not call finalizeSpawn.
        // Choose exactly once before health is scaled; do not touch existing NBT.
        if (converted instanceof InfectedZombieEntity zombie) zombie.setCombatVariant(InfectedVariant.random(level.random));
        else if (converted instanceof InfectedSkeletonEntity skeleton) skeleton.setCombatVariant(InfectedVariant.random(level.random));
        else if (converted instanceof InfectedCreeperEntity creeper) creeper.setCombatVariant(InfectedVariant.random(level.random));
        else if (converted instanceof InfectedSpiderEntity spider) spider.setCombatVariant(InfectedVariant.random(level.random));
        // Слизень: размер переносим до масштабирования здоровья (модификаторы размера
        // применяются в setSlimeSize и меняют getMaxHealth()).
        if (host instanceof net.minecraft.world.entity.monster.Slime source
                && converted instanceof InfectedSlimeBaseEntity slime) {
            slime.setSlimeSize(source.getSize());
        }
        converted.moveTo(host.getX(), host.getY(), host.getZ(), host.getYRot(), host.getXRot());
        converted.setHealth(Math.max(0.01F, Math.min(1.0F, host.getHealth() / host.getMaxHealth())) * converted.getMaxHealth());
        converted.setCustomName(host.getCustomName());
        converted.setCustomNameVisible(host.isCustomNameVisible());
        for (EquipmentSlot slot : EquipmentSlot.values()) converted.setItemSlot(slot, host.getItemBySlot(slot).copy());
        var economicId = com.carnis.mod.economy.HiveNodeIdentity.readEntity(host.getPersistentData(), host.getUUID());
        if (!economicId.isValid() || !economicId.isBound()
                && !com.carnis.mod.economy.LegacyMemberFence.allowed(level, host)) return;
        if (economicId.isBound() && !com.carnis.mod.economy.HiveFocusGame.inherit(level, host, converted)) return;
        if (!level.addFreshEntity(converted)) {
            if (economicId.isBound() && !com.carnis.mod.economy.HiveFocusGame.forgetUnspawned(level, economicId.hive(), converted))
                throw new IllegalStateException("cannot unbind rejected infection conversion");
            return;
        }
        com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=infection_converted parent={} child={} type={} bound={} world_save_atomic=false",
                host.getUUID(), converted.getUUID(), converted.getType(), economicId.isBound());
        applySlow(host, false);
        host.discard();
    }

    /**
     * Превращение носителя в заражённую версию.
     * <p>«Базовая четвёрка» — по одному типу на вид. «Новые мобы» (эндермен, слизень,
     * мститель, разбойник, ведьма, призыватель, разоритель) имеют по два варианта
     * A/B — отдельные EntityType с собственными моделями (как spawn-яйца); вариант
     * выбирается случайно 50/50 при превращении. Возвращает null, если тип не
     * отображается (носитель остаётся как есть, без падения).
     */
    private static Mob createInfectedConversion(ServerLevel level, LivingEntity host) {
        EntityType<?> type = host.getType();
        if (type == EntityType.ZOMBIE) return ModEntities.INFECTED_ZOMBIE.get().create(level);
        if (type == EntityType.SKELETON) return ModEntities.INFECTED_SKELETON.get().create(level);
        if (type == EntityType.CREEPER) return ModEntities.INFECTED_CREEPER.get().create(level);
        if (type == EntityType.SPIDER || type == EntityType.CAVE_SPIDER) return ModEntities.INFECTED_SPIDER.get().create(level);
        boolean variantB = level.random.nextBoolean();
        if (type == EntityType.ENDERMAN) {
            return variantB ? ModEntities.INFECTED_ENDERMAN_B.get().create(level)
                    : ModEntities.INFECTED_ENDERMAN.get().create(level);
        }
        if (type == EntityType.SLIME) {
            return variantB ? ModEntities.INFECTED_SLIME_B.get().create(level)
                    : ModEntities.INFECTED_SLIME.get().create(level);
        }
        if (type == EntityType.VINDICATOR) {
            return variantB ? ModEntities.INFECTED_VINDICATOR_B.get().create(level)
                    : ModEntities.INFECTED_VINDICATOR.get().create(level);
        }
        if (type == EntityType.PILLAGER) {
            return variantB ? ModEntities.INFECTED_PILLAGER_B.get().create(level)
                    : ModEntities.INFECTED_PILLAGER.get().create(level);
        }
        if (type == EntityType.WITCH) {
            return variantB ? ModEntities.INFECTED_WITCH_B.get().create(level)
                    : ModEntities.INFECTED_WITCH.get().create(level);
        }
        if (type == EntityType.EVOKER) {
            return variantB ? ModEntities.INFECTED_EVOKER_B.get().create(level)
                    : ModEntities.INFECTED_EVOKER.get().create(level);
        }
        if (type == EntityType.RAVAGER) {
            return variantB ? ModEntities.INFECTED_RAVAGER_B.get().create(level)
                    : ModEntities.INFECTED_RAVAGER.get().create(level);
        }
        return null;
    }
}
