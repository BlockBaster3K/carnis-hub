#!/usr/bin/env python3
"""Правки кода Пакета 2 «Голоса»: `HiveVoices.java` и 10 классов существ.

Применяется к распакованному Пакету 1 (каталог с `src/main/java/...`):

    python3 p2_patch_code.py /tmp/work/p2

Что делает:
  * создаёт `entity/HiveVoices.java` — перечисление «существо → четыре роли»
    (покой, атака, хурт, смерть); `null` в строке означает, что роли у существа нет;
  * в десяти классах существ добавляет/заменяет геттеры голоса и три явных вызова
    (шёпот сторожа, атака зомби, смерть скелета);
  * зомби и скелету добавляет `playHurtSound` — свой голос хурта при любом здоровье
    (критический звук флешборна из `HiveEntity` его не подменяет).

Каждая замена требует ровно одного вхождения в файле, иначе скрипт падает: повторный
запуск на уже пропатченном каталоге и несовпадение версии исходника не проходят молча.
"""
import os
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/work/p2"
E = os.path.join(ROOT, "src/main/java/com/carnis/mod/entity")

HIVE_VOICES = '''package com.carnis.mod.entity;

import com.carnis.mod.init.ModSounds;
import net.minecraft.sounds.SoundEvent;
import net.minecraftforge.registries.RegistryObject;

/**
 * Голоса существ Улья: одна строка на существо, четыре роли (покой, атака, хурт, смерть).
 * Наборы зарегистрированы в {@link ModSounds} (Пакет 0), файлы лежат в банке.
 * {@code null} в строке — роли у существа нет: метод вернёт {@code null}, и звук не играется.
 * Sound 4.11.0-p2.
 */
public enum HiveVoices {
    INFECTED_SPIDER(ModSounds.INFECTED_CAVE_SPIDER_AMBIENT, null, ModSounds.INFECTED_CAVE_SPIDER_HURT, ModSounds.INFECTED_CAVE_SPIDER_DEATH),
    MAGGOT(ModSounds.INFECTED_SILVERFISH_AMBIENT, null, ModSounds.INFECTED_SILVERFISH_HURT, ModSounds.INFECTED_SILVERFISH_DEATH),
    LARVA(ModSounds.INFECTED_ENDERMITE_AMBIENT, null, ModSounds.INFECTED_ENDERMITE_HURT, ModSounds.INFECTED_ENDERMITE_DEATH),
    TENDRIL(null, null, ModSounds.INFECTED_MAGMA_CUBE_HURT, ModSounds.INFECTED_MAGMA_CUBE_DEATH),
    SENTINEL(ModSounds.INFECTED_VEX_AMBIENT, null, ModSounds.INFECTED_VEX_HURT, ModSounds.INFECTED_VEX_DEATH),
    NEXUS(ModSounds.INFECTED_WARDEN_AMBIENT, null, ModSounds.INFECTED_WARDEN_HURT, ModSounds.INFECTED_WARDEN_DEATH),
    INFECTED_ZOMBIE(ModSounds.INFECTED_HUSK_AMBIENT, ModSounds.INFECTED_HUSK_ATTACK, ModSounds.INFECTED_HUSK_HURT, ModSounds.INFECTED_HUSK_DEATH),
    INFECTED_CREEPER(ModSounds.INFECTED_CREAKING_AMBIENT, null, ModSounds.INFECTED_CREAKING_HURT, ModSounds.INFECTED_CREAKING_DEATH),
    SKYSTALKER(null, null, ModSounds.INFECTED_PHANTOM_HURT, ModSounds.INFECTED_PHANTOM_DEATH),
    INFECTED_SKELETON(ModSounds.INFECTED_STRAY_AMBIENT, null, ModSounds.INFECTED_STRAY_HURT, ModSounds.INFECTED_STRAY_DEATH),
    ;

    private final RegistryObject<SoundEvent> ambient;
    private final RegistryObject<SoundEvent> attack;
    private final RegistryObject<SoundEvent> hurt;
    private final RegistryObject<SoundEvent> death;

    HiveVoices(RegistryObject<SoundEvent> ambient, RegistryObject<SoundEvent> attack,
               RegistryObject<SoundEvent> hurt, RegistryObject<SoundEvent> death) {
        this.ambient = ambient;
        this.attack = attack;
        this.hurt = hurt;
        this.death = death;
    }

    /** Покой. */
    public SoundEvent ambient() { return ambient == null ? null : ambient.get(); }

    /** Атака. */
    public SoundEvent attack() { return attack == null ? null : attack.get(); }

    /** Хурт. */
    public SoundEvent hurt() { return hurt == null ? null : hurt.get(); }

    /** Смерть. */
    public SoundEvent death() { return death == null ? null : death.get(); }
}
'''

PLAY_HURT = '''
    /**
     * Свой голос хурта при любом здоровье: критический звук флешборна (HiveEntity) его не подменяет.
     * Sound 4.11.0-p2.
     */
    @Override
    protected void playHurtSound(DamageSource source) {
        SoundEvent sound = getHurtSound(source);
        if (sound != null) playSound(sound, getSoundVolume(), getVoicePitch());
    }
'''

PATCHES = {
    "InfectedSpiderEntity.java": [
        ("    public InfectedSpiderEntity(EntityType<? extends Spider> type, Level level) {",
         '''    // Свой голос: набор заражённого пещерного паука вместо ванильного паука. Sound 4.11.0-p2.
    @Override
    protected net.minecraft.sounds.SoundEvent getAmbientSound() {
        return HiveVoices.INFECTED_SPIDER.ambient();
    }

    @Override
    protected net.minecraft.sounds.SoundEvent getHurtSound(net.minecraft.world.damagesource.DamageSource source) {
        return HiveVoices.INFECTED_SPIDER.hurt();
    }

    @Override
    protected net.minecraft.sounds.SoundEvent getDeathSound() {
        return HiveVoices.INFECTED_SPIDER.death();
    }

    public InfectedSpiderEntity(EntityType<? extends Spider> type, Level level) {'''),
    ],
    "BiomassMaggotEntity.java": [
        ("import net.minecraft.sounds.SoundEvents;",
         "import net.minecraft.sounds.SoundEvent;\nimport net.minecraft.sounds.SoundEvents;"),
        ("import net.minecraft.world.entity.EntityType;",
         "import net.minecraft.world.damagesource.DamageSource;\nimport net.minecraft.world.entity.EntityType;"),
        ("        goalSelector.addGoal(5, new WaterAvoidingRandomStrollGoal(this, 0.8D));\n    }\n",
         '''        goalSelector.addGoal(5, new WaterAvoidingRandomStrollGoal(this, 0.8D));
    }

    // Свой голос: набор заражённой чешуйницы вместо человеческого «ох». Sound 4.11.0-p2.
    @Override protected SoundEvent getAmbientSound() { return HiveVoices.MAGGOT.ambient(); }
    @Override protected SoundEvent getHurtSound(DamageSource source) { return HiveVoices.MAGGOT.hurt(); }
    @Override protected SoundEvent getDeathSound() { return HiveVoices.MAGGOT.death(); }
'''),
    ],
    "BroodLarvaEntity.java": [
        ("import net.minecraft.sounds.SoundEvents;",
         "import net.minecraft.sounds.SoundEvent;\nimport net.minecraft.sounds.SoundEvents;"),
        ("import net.minecraft.world.entity.EntityType;",
         "import net.minecraft.world.damagesource.DamageSource;\nimport net.minecraft.world.entity.EntityType;"),
        ("        goalSelector.addGoal(3, new WaterAvoidingRandomStrollGoal(this, 0.8D));\n    }\n",
         '''        goalSelector.addGoal(3, new WaterAvoidingRandomStrollGoal(this, 0.8D));
    }

    // Свой голос: набор заражённого эндермита вместо человеческого «ох». Sound 4.11.0-p2.
    @Override protected SoundEvent getAmbientSound() { return HiveVoices.LARVA.ambient(); }
    @Override protected SoundEvent getHurtSound(DamageSource source) { return HiveVoices.LARVA.hurt(); }
    @Override protected SoundEvent getDeathSound() { return HiveVoices.LARVA.death(); }
'''),
    ],
    "ParasiticTendrilEntity.java": [
        ("import net.minecraft.sounds.SoundEvents;",
         "import net.minecraft.sounds.SoundEvent;\nimport net.minecraft.sounds.SoundEvents;"),
        ("import net.minecraft.world.entity.Entity;",
         "import net.minecraft.world.damagesource.DamageSource;\nimport net.minecraft.world.entity.Entity;"),
        ("    @Override public boolean doHurtTarget(Entity target) {",
         '''    // Свой голос хурта и смерти: набор заражённого магмового куба. Sound 4.11.0-p2.
    @Override protected SoundEvent getHurtSound(DamageSource source) { return HiveVoices.TENDRIL.hurt(); }
    @Override protected SoundEvent getDeathSound() { return HiveVoices.TENDRIL.death(); }

    @Override public boolean doHurtTarget(Entity target) {'''),
    ],
    "HiveSentinelEntity.java": [
        ("import com.carnis.mod.init.ModSounds;\n", ""),
        ("import net.minecraft.sounds.SoundSource;",
         "import net.minecraft.sounds.SoundEvent;\nimport net.minecraft.sounds.SoundSource;"),
        ("import net.minecraft.world.effect.MobEffectInstance;",
         "import net.minecraft.world.damagesource.DamageSource;\nimport net.minecraft.world.effect.MobEffectInstance;"),
        ("        if (tickCount % 100 == 0) server.playSound(null, blockPosition(), ModSounds.PHANTOM_WHISPER.get(), SoundSource.HOSTILE, 1.0F, 1.0F);",
         "        if (tickCount % 100 == 0) server.playSound(null, blockPosition(), HiveVoices.SENTINEL.ambient(), SoundSource.HOSTILE, 1.0F, 1.0F);"),
        ("    @Override public void die(net.minecraft.world.damagesource.DamageSource source) {",
         '''    // Свой голос хурта и смерти: набор заражённого векса. Sound 4.11.0-p2.
    @Override protected SoundEvent getHurtSound(DamageSource source) { return HiveVoices.SENTINEL.hurt(); }
    @Override protected SoundEvent getDeathSound() { return HiveVoices.SENTINEL.death(); }

    @Override public void die(net.minecraft.world.damagesource.DamageSource source) {'''),
    ],
    "CerebralNexusEntity.java": [
        ("import net.minecraft.nbt.CompoundTag;\n",
         "import net.minecraft.nbt.CompoundTag;\nimport net.minecraft.sounds.SoundEvent;\n"),
        ("import net.minecraft.world.entity.EntityType;",
         "import net.minecraft.world.damagesource.DamageSource;\nimport net.minecraft.world.entity.EntityType;"),
        ("        targetSelector.addGoal(1, new HurtByTargetGoal(this));\n    }\n",
         '''        targetSelector.addGoal(1, new HurtByTargetGoal(this));
    }
    // Свой голос: набор заражённого надзирателя вместо полной тишины. Sound 4.11.0-p2.
    @Override protected SoundEvent getAmbientSound() { return HiveVoices.NEXUS.ambient(); }
    @Override protected SoundEvent getHurtSound(DamageSource source) { return HiveVoices.NEXUS.hurt(); }
    @Override protected SoundEvent getDeathSound() { return HiveVoices.NEXUS.death(); }
'''),
    ],
    "InfectedZombieEntity.java": [
        ("import com.carnis.mod.init.ModSounds;\n", ""),
        ("import net.minecraft.world.entity.EntityType;",
         "import net.minecraft.world.damagesource.DamageSource;\nimport net.minecraft.world.entity.EntityType;"),
        ('''    @Override
    protected SoundEvent getAmbientSound() {
        return ModSounds.HIVE_SPAWN_IDLE.get();
    }
''',
         '''    // Свой голос: набор заражённого хаска вместо голоса детёныша. Sound 4.11.0-p2.
    @Override
    protected SoundEvent getAmbientSound() {
        return HiveVoices.INFECTED_ZOMBIE.ambient();
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return HiveVoices.INFECTED_ZOMBIE.hurt();
    }

    @Override
    protected SoundEvent getDeathSound() {
        return HiveVoices.INFECTED_ZOMBIE.death();
    }
''' + PLAY_HURT),
        ("            level().playSound(null, blockPosition(), ModSounds.HIVE_SPAWN_ATTACK.get(),",
         "            level().playSound(null, blockPosition(), HiveVoices.INFECTED_ZOMBIE.attack(),"),
    ],
    "InfectedCreeperEntity.java": [
        ("        return ModSounds.HIVE_SPAWN_IDLE.get();", "        return HiveVoices.INFECTED_CREEPER.ambient();"),
        ("        return ModSounds.HIVE_SPAWN_HURT.get();", "        return HiveVoices.INFECTED_CREEPER.hurt();"),
        ("        return ModSounds.HIVE_SPAWN_DEATH.get();", "        return HiveVoices.INFECTED_CREEPER.death();"),
    ],
    "CarnisSkystalkerEntity.java": [
        ("        return ModSounds.HIVE_SPAWN_HURT.get();", "        return HiveVoices.SKYSTALKER.hurt();"),
        ("        return ModSounds.HIVE_SPAWN_DEATH.get();", "        return HiveVoices.SKYSTALKER.death();"),
    ],
    "InfectedSkeletonEntity.java": [
        ('''    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return ModSounds.HIVE_SPAWN_HURT.get();
    }
''',
         '''    // Свой голос: набор заражённого зимогоры вместо голоса детёныша. Sound 4.11.0-p2.
    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return HiveVoices.INFECTED_SKELETON.hurt();
    }
''' + PLAY_HURT),
        ("            level().playSound(null, blockPosition(), ModSounds.HIVE_SPAWN_DEATH.get(),",
         "            level().playSound(null, blockPosition(), HiveVoices.INFECTED_SKELETON.death(),"),
        ("        return ModSounds.HIVE_SPAWN_SKELETON_BONECRACK.get();", "        return HiveVoices.INFECTED_SKELETON.ambient();"),
    ],
}


def main():
    with open(os.path.join(E, "HiveVoices.java"), "w", encoding="utf-8") as fh:
        fh.write(HIVE_VOICES)
    for name, reps in PATCHES.items():
        path = os.path.join(E, name)
        s = open(path, encoding="utf-8").read()
        for old, new in reps:
            n = s.count(old)
            if n != 1:
                raise SystemExit("%s: вхождений %d, ожидалось 1:\n%s" % (name, n, old[:160]))
            s = s.replace(old, new)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(s)
        print("ok", name)
    print("ok HiveVoices.java")


if __name__ == "__main__":
    main()
