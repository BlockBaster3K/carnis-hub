package com.carnis.mod.entity.ai;

import com.carnis.mod.entity.HivemindLinkedMob;
import com.carnis.mod.entity.ParasiticTendrilEntity;
import com.carnis.mod.event.BurrowEvents;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraftforge.registries.ForgeRegistries;

/**
 * Враждебный ванильный моб считает улей врагом (2026-11-29).
 *
 * <p>Лор: для ванильных монстров улей — такая же враждебная сила, как игрок:
 * улей охотится на них, заражает и поглощает. Поэтому зомби, скелет, крипер,
 * паук и прочие враждебные мобы также агрируются на мобов улья, как на
 * игрока. До этой цели враждебный моб воспринимал щупальце (через
 * {@code HuntTendrilGoal}), но игнорировал заражённых и прочих рабов улья.
 *
 * <p>Кого атакуют (точное совпадение с «улей как враг»):
 * <ul>
 *   <li>{@link ParasiticTendrilEntity} — щупальца;</li>
 *   <li>всякий {@link HivemindLinkedMob} — заражённые зомби/скелет/паук/крипер
 *       всех вариаций, стражи, личинки, личинки-маги, Мозговой Нексус
 *       (живой якорь улья).</li>
 * </ul>
 * Зарывшиеся в блок улья мобы ({@link BurrowEvents#BURROWED}) целью не
 * являются: достают их только тогда, когда блок сломан и моб вышел наружу.
 *
 * <p>Игрок, мирные животные и не-ванильные моды по-прежнему решаются своими
 * целями; мобы улья ({@link HivemindLinkedMob}) эту цель не получают — свои
 * своих не бьют.
 */
public final class HuntHiveGoal extends NearestAttackableTargetGoal<Mob> {
    /** Дистанция поиска; согласовано с прежней цельью по щупальцам. */
    private static final double SEARCH_RADIUS = 16.0D;
    /** Период опроса, в тиках. */
    private static final int SCAN_INTERVAL = 10;

    public HuntHiveGoal(Mob hunter) {
        super(hunter, Mob.class, SCAN_INTERVAL, false, false,
                HuntHiveGoal::isHiveEnemy);
        // Дальность ставим явно через TargetingConditions (см. прежний HuntTendrilGoal).
        this.targetConditions = net.minecraft.world.entity.ai.targeting.TargetingConditions
                .forCombat()
                .range(SEARCH_RADIUS)
                .selector(HuntHiveGoal::isHiveEnemy);
    }

    private static boolean isHiveEnemy(LivingEntity candidate) {
        if (!(candidate instanceof Mob mob) || !mob.isAlive()) return false;
        if (mob instanceof HivemindLinkedMob) {
            // Зарытый в плоть моб недосягаем, пока блок улья не сломан.
            return !mob.getPersistentData().getBoolean(BurrowEvents.BURROWED);
        }
        return mob instanceof ParasiticTendrilEntity tendril && !tendril.isStealthed();
    }

    @Override public boolean canContinueToUse() {
        return !(target instanceof ParasiticTendrilEntity tendril && tendril.isStealthed())
                && super.canContinueToUse();
    }

    /** Может ли этот моб вообще охотиться на улей. */
    public static boolean eligible(Mob mob) {
        return mob instanceof Monster && !(mob instanceof HivemindLinkedMob)
                && !(mob instanceof ParasiticTendrilEntity);
    }

    /** Охотник — ванильный моб, а не чужой мод. */
    public static boolean vanillaHunter(Mob mob) {
        ResourceLocation id = ForgeRegistries.ENTITY_TYPES.getKey(mob.getType());
        return id != null && "minecraft".equals(id.getNamespace());
    }
}
