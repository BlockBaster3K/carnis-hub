package com.carnis.mod.event;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.NeuralMossBlock;
import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.init.ModItems;
import com.carnis.mod.world.HiveNetwork;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.event.entity.living.LivingAttackEvent;
import net.minecraftforge.event.entity.living.LivingEvent.LivingTickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

import java.util.List;

/**
 * Споровый Исполин — авторитетные правила купола (ТЗ 2026-11-30, решения Директора).
 *
 * <p>Купол Исполина (регистрируется личинкой при сборке, Kind.SPORE_CANOPY) даёт:
 * <ul>
 *   <li><b>Анти-снайперский туман (ПВО):</b> стрелы и прочее метательное оружие
 *       игроков не ранят никого в радиусе {@value #RADIUS} блоков от вершины
 *       купола — личный состав купола скрыт в споровом мороке;</li>
 *   <li><b>Удушье:</b> игрок без шлема и без респиратора внутри радиуса медленно
 *       теряет полоску воздуха и получает Иссушение (Wither I);</li>
 *   <li><b>Спора-морок:</b> визуальный фон частицами CRIMSON_SPORE;</li>
 *   <li><b>Прореживание:</b> если рядом с запомненной вершиной не осталось плоти/
 *       мембран/жгутов, запись о куполе забывается (купол разрушен).</li>
 * </ul>
 * Небокрылы сбиваются с вершины на цель: отдельная логика — roost/dive цели
 * {@code CarnisSkystalkerEntity}.
 */
@Mod.EventBusSubscriber(modid = CarnisMod.MOD_ID, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class SporeCanopyEvents {
    private static final int RADIUS = 32;

    private SporeCanopyEvents() {
    }

    /** ПВО-купол: метательное оружие игроков не наносит урон в радиусе купола. */
    @SubscribeEvent
    public static void onLivingAttack(LivingAttackEvent event) {
        LivingEntity victim = event.getEntity();
        if (!(victim.level() instanceof ServerLevel server)) return;
        if (!(event.getSource().getDirectEntity() instanceof net.minecraft.world.entity.projectile.Projectile)) return;
        if (!(event.getSource().getEntity() instanceof net.minecraft.world.entity.player.Player)) return;
        if (HiveNetwork.sporeCanopyNear(server, victim.blockPosition(), RADIUS)) {
            event.setCanceled(true);
        }
    }

    /** Миазмы купола: морок, удушение незащищённого игрока, прореживание протухших записей. */
    @SubscribeEvent
    public static void onLivingTick(LivingTickEvent event) {
        LivingEntity entity = event.getEntity();
        if (!(entity.level() instanceof ServerLevel server)) return;
        long t = server.getGameTime();
        if (t % 10 != 0) return;

        List<BlockPos> cores = HiveNetwork.get(server).positions(HiveNetwork.Kind.SPORE_CANOPY, entity.blockPosition(), RADIUS);
        if (cores.isEmpty()) return;

        // Визуал: споровый морок внутри купола.
        if (server.random.nextFloat() < 0.4F) {
            server.sendParticles(net.minecraft.core.particles.ParticleTypes.CRIMSON_SPORE,
                    entity.getX() + (server.random.nextDouble() - 0.5D) * 2.0D,
                    entity.getY() + server.random.nextDouble() * 2.0D,
                    entity.getZ() + (server.random.nextDouble() - 0.5D) * 2.0D,
                    1, 0.2D, 0.2D, 0.2D, 0.0D);
        }

        // Удушение: только игроки без шлема и без фильтра купола.
        if (entity instanceof net.minecraft.world.entity.player.Player player
                && !player.isCreative() && !player.isSpectator()
                && !NeuralMossBlock.isHive(player)
                && t % 20 == 0) {
            ItemStack head = player.getInventory().armor.get(3);
            boolean filter = head.is(ModItems.RESPIRATOR.get());
            boolean helmet = head.getItem() instanceof ArmorItem armor
                    && armor.getType() == ArmorItem.Type.HELMET;
            if (!filter && !helmet) {
                player.setAirSupply(Math.max(player.getAirSupply() - 10, 1));
                player.addEffect(new MobEffectInstance(MobEffects.WITHER, 60, 0, true, false));
            }
        }

        // Прореживание: купол без плоти/мембран рядом забывается.
        if (t % 200 == 0) {
            for (BlockPos core : cores) {
                if (canopyAlive(server, core)) continue;
                HiveNetwork.removeSporeCanopy(server, core);
            }
        }
    }

    /** Жив ли купол: есть ли рядом плоть/мембраны/жгуты. Незагруженные чанки считаем живыми. */
    private static boolean canopyAlive(ServerLevel server, BlockPos core) {
        for (int dy = -8; dy <= 1; dy++) {
            BlockPos min = core.offset(-2, dy, -2);
            BlockPos max = core.offset(2, dy, 2);
            for (BlockPos p : BlockPos.betweenClosed(min, max)) {
                if (!server.hasChunkAt(p)) return true;
                net.minecraft.world.level.block.state.BlockState state = server.getBlockState(p);
                if (state.is(ModBlocks.LIVING_FLESH.get())
                        || state.is(ModBlocks.FLESH_BULB.get())
                        || state.is(ModBlocks.SPORE_TENDRILS.get())
                        || state.is(ModBlocks.SPORE_TENDRILS_PLANT.get())) {
                    return true;
                }
            }
        }
        return false;
    }
}
