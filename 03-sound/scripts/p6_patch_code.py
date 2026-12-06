#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Правки кода Пакета 6 «Игрок»: 11 файлов Java (CARNIS_Sound_Plan.md §7).

    python3 p6_patch_code.py <эталон> <каталог патча>

Эталон — распакованный Пакет 5 (каталог с `src/main/java/...`); в каталог патча
записываются только изменённые файлы в раскладке пакета
(`<патч>/src/main/java/com/carnis/mod/...`). Эталон не меняется.

Что делает:
  * `init/ModSounds.java` — пять новых событий: `player_heartbeat`, `infection_stage_1…3`,
    `spore_puff`;
  * `client/PlayerHallucinationHandler.java` — сердцебиение игрока (не позиционное; темп,
    высота и громкость по стадии), шёпот со случайным положением и высотой, стингеры стадий,
    редкий `phantom_creeper` на 3-й стадии;
  * восемь снарядов — по одной строке звука попадания (у иглы и стрелы — звук попадания
    `AbstractArrow` переопределён на карнис-событие);
  * `entity/ai/MiasmaAuraGoal.java` — аура Miasma Incubator помечается тихой: она
    пересоздаётся каждые 2 с, и звук контакта облака не нужен.

Каждая замена требует ровно одного вхождения в файле, иначе скрипт падает: повторный
запуск на уже пропатченном каталоге и несовпадение версии исходника не проходят молча.
"""
import os
import sys

JAVA = "src/main/java/com/carnis/mod/"

PATCHES = {
    "init/ModSounds.java": [
        (
            '    public static final RegistryObject<SoundEvent> PHANTOM_WHISPER =\n'
            '            registerVariableRangeSound("phantom_whisper");\n',
            '    public static final RegistryObject<SoundEvent> PHANTOM_WHISPER =\n'
            '            registerVariableRangeSound("phantom_whisper");\n'
            '\n'
            '    // Пакет 6 «Игрок»: сердцебиение игрока и стингеры стадий заражения (не позиционные)\n'
            '    public static final RegistryObject<SoundEvent> PLAYER_HEARTBEAT =\n'
            '            registerVariableRangeSound("player_heartbeat");\n'
            '    public static final RegistryObject<SoundEvent> INFECTION_STAGE_1 =\n'
            '            registerVariableRangeSound("infection_stage_1");\n'
            '    public static final RegistryObject<SoundEvent> INFECTION_STAGE_2 =\n'
            '            registerVariableRangeSound("infection_stage_2");\n'
            '    public static final RegistryObject<SoundEvent> INFECTION_STAGE_3 =\n'
            '            registerVariableRangeSound("infection_stage_3");\n',
        ),
        (
            '    public static final RegistryObject<SoundEvent> PUSTULE_BURST =\n'
            '            registerVariableRangeSound("pustule_burst");\n',
            '    public static final RegistryObject<SoundEvent> PUSTULE_BURST =\n'
            '            registerVariableRangeSound("pustule_burst");\n'
            '\n'
            '    // Пакет 6 «Игрок»: споры выходят наружу (гранула, облако)\n'
            '    public static final RegistryObject<SoundEvent> SPORE_PUFF =\n'
            '            registerVariableRangeSound("spore_puff");\n',
        ),
    ],
    "client/PlayerHallucinationHandler.java": [
        (
            'import net.minecraft.client.player.LocalPlayer;\n',
            'import net.minecraft.client.player.LocalPlayer;\n'
            'import net.minecraft.client.resources.sounds.SimpleSoundInstance;\n',
        ),
        (
            '    private static int soundDelay;\n'
            '    private static int whisperDelay = -1;\n'
            '    private static int spasm;\n'
            '    private static int agonyTicks;\n'
            '    private PlayerHallucinationHandler() { }\n',
            '    private static int soundDelay;\n'
            '    private static int whisperDelay = -1;\n'
            '    private static int heartbeatDelay;\n'
            '    private static int spasm;\n'
            '    private static int agonyTicks;\n'
            '    /** Стадия заражения на прошлом тике; -1 — ещё не известна (вход в мир). */\n'
            '    private static int lastStage = -1;\n'
            '    /** Темп сердцебиения: тиков между ударами по стадиям 0…4. Файл длится 0,62 с (12,4 тика). */\n'
            '    private static final int[] HEARTBEAT_TICKS = {0, 30, 24, 19, 15};\n'
            '    /** Высота сердцебиения по стадиям. */\n'
            '    private static final float[] HEARTBEAT_PITCH = {1.0F, 0.90F, 1.0F, 1.08F, 1.16F};\n'
            '    /** Громкость сердцебиения по стадиям (домножается на громкость галлюцинаций). */\n'
            '    private static final float[] HEARTBEAT_VOLUME = {0.0F, 0.5F, 0.7F, 0.85F, 1.0F};\n'
            '    private PlayerHallucinationHandler() { }\n',
        ),
        (
            '        int stage = ClientInfectionData.stage();\n'
            '        if (mc.level == null || player == null || !player.isAlive() || player.isSpectator() || stage == 0) {\n'
            '            soundDelay = 0; whisperDelay = -1; spasm = 0; agonyTicks = 0; return;\n'
            '        }\n',
            '        int stage = ClientInfectionData.stage();\n'
            '        if (mc.level == null || player == null || !player.isAlive() || player.isSpectator()) {\n'
            '            soundDelay = 0; whisperDelay = -1; heartbeatDelay = 20; spasm = 0; agonyTicks = 0;\n'
            '            lastStage = -1; return;\n'
            '        }\n'
            '        if (stage == 0) {\n'
            '            soundDelay = 0; whisperDelay = -1; heartbeatDelay = 20; spasm = 0; agonyTicks = 0;\n'
            '            lastStage = 0; return;\n'
            '        }\n'
            '        // стадия выросла на этом тике (не при входе в мир) — стингер стадии\n'
            '        boolean stageUp = lastStage >= 0 && stage > lastStage && stage <= 3;\n'
            '        lastStage = stage;\n',
        ),
        (
            '        if (!CarnisConfig.CLIENT.hallucinationSoundsEnabled.get()) { whisperDelay = -1; return; }\n'
            '        tickWhisper(mc, player);\n'
            '        if (soundDelay > 0) { soundDelay--; return; }\n'
            '        float volume = CarnisConfig.CLIENT.hallucinationSoundVolume.get().floatValue();\n'
            '        volume *= com.carnis.mod.item.NeuroWeave.infectionMultiplier(player);\n'
            '        if (volume > 0) {\n',
            '        if (!CarnisConfig.CLIENT.hallucinationSoundsEnabled.get()) { whisperDelay = -1; return; }\n'
            '        float volume = CarnisConfig.CLIENT.hallucinationSoundVolume.get().floatValue();\n'
            '        volume *= com.carnis.mod.item.NeuroWeave.infectionMultiplier(player);\n'
            '        if (stageUp) playStageStinger(mc, stage, volume);\n'
            '        tickHeartbeat(mc, stage, volume);\n'
            '        tickWhisper(mc, player);\n'
            '        if (soundDelay > 0) { soundDelay--; return; }\n'
            '        if (volume > 0) {\n',
        ),
        (
            '            if (agonyTicks > 0) {\n'
            '                sound = agonyTicks == 1 ? ModSounds.AMALGAM_ROAR.get() : ModSounds.HEARTBEAT_LOOP.get();\n'
            '                pos = player.position().add(0, 1, 0);\n'
            '                volume *= .4F + .6F * agonyTicks / 100.0F;\n'
            '                soundDelay = 29 + agonyTicks / 10;\n'
            '            } else {\n'
            '                boolean whisper = stage == 1 || player.getRandom().nextBoolean();\n'
            '                sound = whisper ? null : ModSounds.PHANTOM_FOOTSTEPS.get();\n'
            '                if (stage == 1 && player.getRandom().nextBoolean()) sound = ModSounds.HEARTBEAT_LOOP.get();\n'
            '                Vec3 behind = player.getLookAngle().multiply(1, 0, 1).normalize().scale(-2.5D);\n',
            '            if (agonyTicks > 0) {\n'
            '                // агония: рёв в начале; дальше — только сердцебиение (tickHeartbeat, стадия 4)\n'
            '                sound = agonyTicks == 1 ? ModSounds.AMALGAM_ROAR.get() : null;\n'
            '                pos = player.position().add(0, 1, 0);\n'
            '                volume *= .4F + .6F * agonyTicks / 100.0F;\n'
            '                soundDelay = 29 + agonyTicks / 10;\n'
            '            } else {\n'
            '                boolean whisper = stage == 1 || player.getRandom().nextBoolean();\n'
            '                sound = whisper ? null : ModSounds.PHANTOM_FOOTSTEPS.get();\n'
            '                // 3-я стадия и выше: изредка — шипение крипера, которого нет\n'
            '                if (stage >= 3 && player.getRandom().nextInt(6) == 0) sound = ModSounds.PHANTOM_CREEPER.get();\n'
            '                Vec3 behind = player.getLookAngle().multiply(1, 0, 1).normalize().scale(-2.5D);\n',
        ),
        (
            '        float volume = whisperVolume(infection) * configuredVolume * protection;\n'
            '        Vec3 behind = player.getLookAngle().multiply(1, 0, 1).normalize().scale(-2.5D);\n'
            '        Vec3 pos = player.position().add(behind).add(0, .6D, 0);\n'
            '        mc.level.playLocalSound(pos.x, pos.y, pos.z, ModSounds.PHANTOM_WHISPER.get(),\n'
            '                SoundSource.AMBIENT, volume, 1.0F, false);\n'
            '        whisperDelay = nextWhisperDelay(infection, player.getRandom());\n'
            '    }\n',
            '        float volume = whisperVolume(infection) * configuredVolume * protection;\n'
            '        // шёпот — с любой стороны, на разном расстоянии и высоте; высота тона тоже случайна\n'
            '        RandomSource random = player.getRandom();\n'
            '        double angle = random.nextDouble() * Math.PI * 2.0D;\n'
            '        double distance = 1.6D + random.nextDouble() * 0.9D;\n'
            '        Vec3 pos = player.position().add(Math.cos(angle) * distance, 0.5D + random.nextDouble() * 0.4D,\n'
            '                Math.sin(angle) * distance);\n'
            '        float pitch = 0.85F + random.nextFloat() * 0.3F;\n'
            '        mc.level.playLocalSound(pos.x, pos.y, pos.z, ModSounds.PHANTOM_WHISPER.get(),\n'
            '                SoundSource.AMBIENT, volume, pitch, false);\n'
            '        whisperDelay = nextWhisperDelay(infection, random);\n'
            '    }\n'
            '\n'
            '    /** Стингер при переходе на стадию 1, 2 или 3: не позиционный, «внутри головы». */\n'
            '    private static void playStageStinger(Minecraft mc, int stage, float volume) {\n'
            '        if (volume <= 0) return;\n'
            '        SoundEvent sound = switch (stage) {\n'
            '            case 1 -> ModSounds.INFECTION_STAGE_1.get();\n'
            '            case 2 -> ModSounds.INFECTION_STAGE_2.get();\n'
            '            default -> ModSounds.INFECTION_STAGE_3.get();\n'
            '        };\n'
            '        mc.getSoundManager().play(SimpleSoundInstance.forLocalAmbience(sound, 1.0F, volume));\n'
            '    }\n'
            '\n'
            '    /** Сердцебиение игрока: не позиционное; темп, высота и громкость зависят от стадии. */\n'
            '    private static void tickHeartbeat(Minecraft mc, int stage, float volume) {\n'
            '        if (--heartbeatDelay > 0) return;\n'
            '        int s = Math.min(stage, 4);\n'
            '        heartbeatDelay = HEARTBEAT_TICKS[s];\n'
            '        if (volume <= 0) return;\n'
            '        mc.getSoundManager().play(SimpleSoundInstance.forLocalAmbience(\n'
            '                ModSounds.PLAYER_HEARTBEAT.get(), HEARTBEAT_PITCH[s], volume * HEARTBEAT_VOLUME[s]));\n'
            '    }\n',
        ),
    ],
    "entity/FleshSpatProjectileEntity.java": [
        (
            'import com.carnis.mod.init.ModItems;\n',
            'import com.carnis.mod.init.ModItems;\n'
            'import com.carnis.mod.init.ModSounds;\n',
        ),
        (
            'import net.minecraft.server.level.ServerPlayer;\n',
            'import net.minecraft.server.level.ServerPlayer;\n'
            'import net.minecraft.sounds.SoundSource;\n',
        ),
        (
            '            server.sendParticles(ParticleTypes.ITEM_SLIME, getX(), getY(), getZ(), 14, .2, .2, .2, .03);\n'
            '            discard();\n',
            '            server.sendParticles(ParticleTypes.ITEM_SLIME, getX(), getY(), getZ(), 14, .2, .2, .2, .03);\n'
            '            server.playSound(null, getX(), getY(), getZ(), ModSounds.COMBAT_FLESH_HIT.get(), SoundSource.HOSTILE, 1.0F, 1.0F);\n'
            '            discard();\n',
        ),
    ],
    "entity/CarnisSporeBombEntity.java": [
        (
            'import com.carnis.mod.init.ModItems;\n',
            'import com.carnis.mod.init.ModItems;\n'
            'import com.carnis.mod.init.ModSounds;\n',
        ),
        (
            'import net.minecraft.server.level.ServerLevel;\n',
            'import net.minecraft.server.level.ServerLevel;\n'
            'import net.minecraft.sounds.SoundSource;\n',
        ),
        (
            '        server.addFreshEntity(cloud);\n',
            '        server.addFreshEntity(cloud);\n'
            '        server.playSound(null, getX(), getY(), getZ(), ModSounds.PUSTULE_BURST.get(), SoundSource.HOSTILE, 1.0F, 1.0F);\n',
        ),
    ],
    "entity/SporePelletEntity.java": [
        (
            'import com.carnis.mod.init.ModItems;\n',
            'import com.carnis.mod.init.ModItems;\n'
            'import com.carnis.mod.init.ModSounds;\n',
        ),
        (
            'import net.minecraft.server.level.ServerLevel;\n',
            'import net.minecraft.server.level.ServerLevel;\n'
            'import net.minecraft.sounds.SoundSource;\n',
        ),
        (
            '        if (!(level() instanceof ServerLevel server)) return;\n'
            '        if (result.getType() == HitResult.Type.BLOCK) {\n',
            '        if (!(level() instanceof ServerLevel server)) return;\n'
            '        server.playSound(null, getX(), getY(), getZ(), ModSounds.SPORE_PUFF.get(), SoundSource.HOSTILE, 1.0F, 1.0F);\n'
            '        if (result.getType() == HitResult.Type.BLOCK) {\n',
        ),
    ],
    "entity/AcidLobProjectile.java": [
        (
            'import com.carnis.mod.init.ModItems;\n',
            'import com.carnis.mod.init.ModItems;\n'
            'import com.carnis.mod.init.ModSounds;\n',
        ),
        (
            'import net.minecraft.server.level.ServerLevel;\n',
            'import net.minecraft.server.level.ServerLevel;\n'
            'import net.minecraft.sounds.SoundSource;\n',
        ),
        (
            '        server.addFreshEntity(puddle);\n',
            '        server.addFreshEntity(puddle);\n'
            '        server.playSound(null, getX(), getY(), getZ(), ModSounds.ACID_SPLASH.get(), SoundSource.HOSTILE, 1.0F, 1.0F);\n',
        ),
    ],
    "entity/BoneNeedleProjectile.java": [
        (
            'import net.minecraft.world.entity.EntityType;\n',
            'import com.carnis.mod.init.ModSounds;\n'
            'import net.minecraft.sounds.SoundEvent;\n'
            'import net.minecraft.world.entity.EntityType;\n',
        ),
        (
            '            living.hurt(level().damageSources().magic(), 2.5F);\n'
            '        }\n'
            '    }\n'
            '}\n',
            '            living.hurt(level().damageSources().magic(), 2.5F);\n'
            '        }\n'
            '    }\n'
            '\n'
            '    /** Звук попадания иглы (по цели и по блоку) — карнис-звук дротика вместо ванильной стрелы. */\n'
            '    @Override\n'
            '    protected SoundEvent getDefaultHitGroundSoundEvent() {\n'
            '        return ModSounds.DART_HIT.get();\n'
            '    }\n'
            '}\n',
        ),
    ],
    "entity/CarnisPiercingArrow.java": [
        (
            'import net.minecraft.world.entity.EntityType;\n',
            'import com.carnis.mod.init.ModSounds;\n'
            'import net.minecraft.sounds.SoundEvent;\n'
            'import net.minecraft.world.entity.EntityType;\n',
        ),
        (
            '            living.hurt(level().damageSources().magic(), armorPiercingBonus);\n'
            '        }\n'
            '    }\n'
            '}\n',
            '            living.hurt(level().damageSources().magic(), armorPiercingBonus);\n'
            '        }\n'
            '    }\n'
            '\n'
            '    /** Звук попадания стрелы (по цели и по блоку) — карнис-удар вместо ванильной стрелы. */\n'
            '    @Override\n'
            '    protected SoundEvent getDefaultHitGroundSoundEvent() {\n'
            '        return ModSounds.COMBAT_BLOCK_STAB.get();\n'
            '    }\n'
            '}\n',
        ),
    ],
    "entity/HiveSporeCloudEntity.java": [
        (
            'import com.carnis.mod.init.ModEffects;\n',
            'import com.carnis.mod.init.ModEffects;\n'
            'import com.carnis.mod.init.ModSounds;\n',
        ),
        (
            'import net.minecraft.server.level.ServerPlayer;\n',
            'import net.minecraft.server.level.ServerPlayer;\n'
            'import net.minecraft.sounds.SoundSource;\n',
        ),
        (
            '                if (living instanceof ServerPlayer player) PlayerInfectionApi.addInfection(player, 20F);\n',
            '                if (living instanceof ServerPlayer player) {\n'
            '                    PlayerInfectionApi.addInfection(player, 20F);\n'
            '                    // облако накрыло игрока: звук контакта (у тихих облаков-аур его нет)\n'
            '                    if (!isSilent()) server.playSound(null, player.getX(), player.getY(), player.getZ(),\n'
            '                            ModSounds.SPORE_PUFF.get(), SoundSource.HOSTILE, 1.0F, 1.0F);\n'
            '                }\n',
        ),
    ],
    "entity/AcidPuddleEntity.java": [
        (
            'import com.carnis.mod.init.ModEffects;\n',
            'import com.carnis.mod.init.ModEffects;\n'
            'import com.carnis.mod.init.ModSounds;\n',
        ),
        (
            'import net.minecraft.server.level.ServerLevel;\n',
            'import net.minecraft.server.level.ServerLevel;\n'
            'import net.minecraft.server.level.ServerPlayer;\n'
            'import net.minecraft.sounds.SoundSource;\n',
        ),
        (
            'import net.minecraft.world.level.Level;\n',
            'import net.minecraft.world.level.Level;\n'
            'import java.util.HashSet;\n'
            'import java.util.Set;\n'
            'import java.util.UUID;\n',
        ),
        (
            'public final class AcidPuddleEntity extends AreaEffectCloud {\n'
            '    public AcidPuddleEntity(EntityType<? extends AcidPuddleEntity> type, Level level) {\n',
            'public final class AcidPuddleEntity extends AreaEffectCloud {\n'
            '    /** Игроки, которых лужа уже обожгла: звук контакта — один раз на лужу и игрока. */\n'
            '    private final Set<UUID> inside = new HashSet<>();\n'
            '    public AcidPuddleEntity(EntityType<? extends AcidPuddleEntity> type, Level level) {\n',
        ),
        (
            '            if (dx * dx + dz * dz > radius * radius) continue;\n'
            '            living.hurt(server.damageSources().magic(), 1.5F);\n',
            '            if (dx * dx + dz * dz > radius * radius) continue;\n'
            '            // игрок вступил в лужу: всплеск под ногами, один раз на лужу и игрока\n'
            '            if (living instanceof ServerPlayer player && inside.add(player.getUUID())) {\n'
            '                server.playSound(null, player.getX(), player.getY(), player.getZ(),\n'
            '                        ModSounds.ACID_SPLASH.get(), SoundSource.HOSTILE, 0.8F, 1.0F);\n'
            '            }\n'
            '            living.hurt(server.damageSources().magic(), 1.5F);\n',
        ),
    ],
    "entity/ai/MiasmaAuraGoal.java": [
        (
            '        cloud.setOwner(holder);\n',
            '        cloud.setOwner(holder);\n'
            '        cloud.setSilent(true); // аура постоянная: звук контакта не нужен\n',
        ),
    ],
}


def patched(text, reps, name):
    for old, new in reps:
        n = text.count(old)
        if n != 1:
            raise SystemExit("%s: вхождений %d, ожидалось 1:\n%s" % (name, n, old[:200]))
        text = text.replace(old, new)
    return text


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    src_root, out_root = sys.argv[1], sys.argv[2]
    for name, reps in PATCHES.items():
        with open(os.path.join(src_root, JAVA + name), encoding="utf-8") as fh:
            text = fh.read()
        text = patched(text, reps, name)
        out = os.path.join(out_root, JAVA + name)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
        print("ok", name)
    print("файлов: %d" % len(PATCHES))


if __name__ == "__main__":
    main()
