package com.carnis.mod.client.renderer;

import com.carnis.mod.CarnisMod;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import net.minecraft.client.Minecraft;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.Resource;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.Property;

import java.io.InputStreamReader;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Эмиссивные квады «glow-прохода» для структур Улья (2026-12-01, пакет художника
 * {@code Carnis_HivePlus_FleshQuadrants.zip}).
 *
 * <p>Идея. Блоки структур — обычные JSON-модели с {@code forge:composite}
 * (cutout + translucent {@code _glow}-дочерняя модель). Translucent-проход не
 * является полноярким, поэтому циан {@code #00FFFF} в темноте не виден —
 * художник требует emissive-проходового хука. Блоки НЕ являются Geckolib-
 * структурой, поэтому вместо {@code GeoBlockRenderer+OptionalGlowLayer}
 * (так запрошено в README художника, но неприменимо к ванильным блокам)
 * используется ближайший рабочий прецедент этого jar —
 * {@code FleshBulbEmissiveBaker}: квады БАКУТСЯ В РАНТАЙМЕ из моделей
 * {@code carnis:block/<name>_glow} (та же геометрия, что у сам-модельерного
 * cutout-прохода, та же текстура-glowmask — свечение по построению
 * совпадает с геометрией блока).
 *
 * <p>Отличия от {@code FleshBulbEmissiveBaker}:
 * <ul>
 *   <li>источник — ВСЕГДА дочерняя {@code *_glow} модель (её генерация —
 *       байт-точная трансформация cutout: cutout → translucent + все ссылки
 *       на текстуры заменены на {@code <name>_glowmask});</li>
 *   <li>блокстейт-разбор общий: {@code variants} (точный ключ из свойств
 *       блока, имена свойств в порядке возрастания — конвенция vanilla)
 *       и {@code multipart} (AND-матчер по ветке {@code when}) со смещением
 *       {@code y} (кратно 90°, иначе ветка пропускается);</li>
 *   <li>элементы с {@code rotation} поддерживаются ТОЛЬКО по оси {@code y}
 *       (кросс-плоскости жгутов, {@code angle=45}); x/z — ветка
 *       пропускается с предупреждением (свечения у такого элемента не будет,
 *       краша не будет);</li>
 *   <li>{@code uvlock} игнорируется: UV никогда не поворачиваются —
 *       это и есть смысл uvlock для горизонтальных граней;</li>
 *   <li>знак угла y-поворота соответствует записи блокстейтов майнкрафта
 *       ({@code north→east при +90°}) и по той же конвенции применяется
 *       к y-поворотам элементов (x' = x·cosθ − z·sinθ; z' = x·sinθ + z·cosθ).
 *       Независимо проверить в игре нельзя (интегратор без клиента).</li>
 * </ul>
 *
 * <p>Любая нечитаемая ветка (нет блокстейта/модели/UV, невалидный JSON) —
 * пропуск свечения с предупреждением; блок продолжает рендериться без
 * прохода. Ничего не бросает наружу.
 */
public final class HiveGlowBakery {
    private static final org.slf4j.Logger LOGGER = CarnisMod.LOGGER;
    private static final float OFFSET = 0.0025F;
    /** Сторона блока в пикселях (элементы моделей уже в 0..16). */
    private static final float BLOCK = 16.0F;
    /** Масштаб UV: граней в [0,16], текстура 64×64. */
    private static final float TEX = 16.0F;
    private static final String[] FACES = {"up", "down", "north", "south", "east", "west"};

    /** Одна эмиссив-текстура (glowmask) + подготовленные квады. */
    public static final class QuadSet {
        public final ResourceLocation texture;
        public final float[][] quads;

        private QuadSet(ResourceLocation texture, float[][] quads) {
            this.texture = texture;
            this.quads = quads;
        }
    }

    private static ResourceManager cachedManager;
    private static final Map<String, List<QuadSet>> CACHE = new HashMap<>();

    private record BakedMask(ResourceLocation texture, float[] vertices) { }
    private static final Map<net.minecraft.client.renderer.block.model.BakedQuad, BakedMask> BAKED_CACHE = new java.util.WeakHashMap<>();
    public static void clearCaches() { CACHE.clear(); BAKED_CACHE.clear(); cachedManager = null; }
    private HiveGlowBakery() { }

    /** Эмиссив-квады для текущего состояния блока. Никогда не null. */
    public static List<QuadSet> glow(BlockState state) {
        ResourceManager manager = Minecraft.getInstance().getResourceManager();
        if (cachedManager != manager) {
            cachedManager = manager;
            CACHE.clear();
        }
        ResourceLocation id = BuiltInRegistries.BLOCK.getKey(state.getBlock());
        String path = id.getPath();
        String key = path + "|" + stateKey(state);
        List<QuadSet> cached = CACHE.get(key);
        if (cached != null) {
            return cached;
        }
        List<QuadSet> result = resolve(manager, id, path, state);
        CACHE.put(key, result);
        return result;
    }

    /**
     * Variant of the Hive bakery for vanilla-baked models. Reuses the exact
     * selected quads, UV lock and x/y rotations rather than approximating them
     * from JSON. Reset the seed for every face, just as ModelBlockRenderer does.
     * The handoff's *_e images are pixel-aligned with their diffuse sprites.
     */
    public static List<QuadSet> bakedGlow(net.minecraft.world.level.Level level,
                                          net.minecraft.core.BlockPos pos, BlockState state) {
        var model = Minecraft.getInstance().getBlockRenderer().getBlockModel(state);
        var random = net.minecraft.util.RandomSource.create();
        long seed = state.getSeed(pos);
        Map<ResourceLocation, List<float[]>> byTexture = new java.util.LinkedHashMap<>();
        for (net.minecraft.core.Direction side : net.minecraft.core.Direction.values()) {
            if (net.minecraft.world.level.block.Block.shouldRenderFace(state, level, pos, side, pos.relative(side))) {
                random.setSeed(seed);
                addBakedQuads(byTexture, model.getQuads(state, side, random));
            }
        }
        random.setSeed(seed);
        addBakedQuads(byTexture, model.getQuads(state, null, random));
        List<QuadSet> sets = new ArrayList<>();
        byTexture.forEach((texture, quads) -> sets.add(new QuadSet(texture, quads.toArray(new float[0][]))));
        return sets;
    }

    private static void addBakedQuads(Map<ResourceLocation, List<float[]>> byTexture,
                                      List<net.minecraft.client.renderer.block.model.BakedQuad> quads) {
        for (var quad : quads) {
            BakedMask result = BAKED_CACHE.get(quad);
            if (result == null) {
                result = bakeMask(quad);
                if (result == null) continue;
                BAKED_CACHE.put(quad, result);
            }
            byTexture.computeIfAbsent(result.texture(), ignored -> new ArrayList<>()).add(result.vertices());
        }
    }

    private static BakedMask bakeMask(net.minecraft.client.renderer.block.model.BakedQuad quad) {
        var sprite = quad.getSprite();
        ResourceLocation id = sprite.contents().name();
        String path = id.getPath();
        if (!id.getNamespace().equals(CarnisMod.MOD_ID)
                || !(path.matches("block/vein_t[1-4]_var[1-3]")
                     || path.matches("block/(living|charred|fireproof|ossified)_flesh_[0-3]")
                     || path.matches("block/(calcified_stone|porous_bone_block|veined_soil|spore_membrane_leaves)(?:_v[12])?")
                     || path.matches("block/necrotic_log_(?:side|top)(?:_v[12])?")
                     || path.equals("block/hive_membrane"))) return null;
        String mask = path.equals("block/hive_membrane") ? "block/flesh_membrane_block" : path;
        ResourceLocation texture = new ResourceLocation(id.getNamespace(), "textures/" + mask + "_e.png");
        int[] data = quad.getVertices();
        int stride = data.length / 4;
        var direction = quad.getDirection();
        float nx = direction.getStepX(), ny = direction.getStepY(), nz = direction.getStepZ();
        float[] result = new float[23];
        for (int i = 0; i < 4; i++) {
            int src = i * stride, dst = i * 5;
            result[dst] = Float.intBitsToFloat(data[src]) + nx * 0.0005F;
            result[dst + 1] = Float.intBitsToFloat(data[src + 1]) + ny * 0.0005F;
            result[dst + 2] = Float.intBitsToFloat(data[src + 2]) + nz * 0.0005F;
            result[dst + 3] = sprite.getUOffset(Float.intBitsToFloat(data[src + 4])) / 16.0F;
            result[dst + 4] = sprite.getVOffset(Float.intBitsToFloat(data[src + 5])) / 16.0F;
        }
        result[20] = nx; result[21] = ny; result[22] = nz;
        return new BakedMask(texture, result);
    }

    // ------------------------------------------------------------------ resolve

    /** Ключ варианта по конвенции vanilla: имена свойств в порядке возрастания. */
    private static String stateKey(BlockState state) {
        List<Property<?>> props = new ArrayList<>(state.getProperties());
        props.sort(Comparator.comparing(Property::getName));
        StringBuilder sb = new StringBuilder();
        for (Property<?> prop : props) {
            if (sb.length() > 0) {
                sb.append(',');
            }
            sb.append(prop.getName()).append('=').append(valueString(prop, state));
        }
        return sb.toString();
    }

    @SuppressWarnings({"unchecked", "rawtypes"})
    private static String valueString(Property<?> prop, BlockState state) {
        return ((Property) prop).getName(state.getValue(prop));
    }

    private static List<QuadSet> resolve(ResourceManager manager, ResourceLocation id,
                                         String path, BlockState state) {
        JsonObject blockstate = readJson(manager,
                new ResourceLocation(id.getNamespace(), "blockstates/" + path + ".json"));
        if (blockstate == null) {
            // У мода есть блоки без reservoir-блокстейта (датаген) — это не ошибка.
            return List.of();
        }
        List<QuadSet> out = new ArrayList<>();
        try {
            JsonObject variants = blockstate.getAsJsonObject("variants");
            if (variants != null) {
                JsonElement variant = variants.get(stateKey(state));
                if (variant == null) {
                    LOGGER.warn("HiveGlow: для {} нет варианта «{}» — свечение пропущено", id, stateKey(state));
                    return out;
                }
                collectVariant(manager, variant, out, id);
                return out;
            }
            JsonArray multipart = blockstate.getAsJsonArray("multipart");
            if (multipart != null) {
                for (JsonElement element : multipart) {
                    if (!element.isJsonObject()) {
                        continue;
                    }
                    JsonObject part = element.getAsJsonObject();
                    if (!matchesWhen(part.getAsJsonObject("when"), state)) {
                        continue;
                    }
                    collectVariant(manager, part.getAsJsonObject("apply"), out, id);
                }
                return out;
            }
            LOGGER.warn("HiveGlow: в блокстейта {} нет variants/multipart — свечение пропущено", id);
        } catch (Exception e) {
            LOGGER.warn("HiveGlow: не разобран блокстейт {}: {}", id, e.toString());
        }
        return out;
    }

    private static boolean matchesWhen(JsonObject when, BlockState state) {
        if (when == null) {
            return true; // запись без условий применяется всегда
        }
        for (Map.Entry<String, JsonElement> entry : when.entrySet()) {
            String want = entry.getValue().getAsString();
            Property<?> match = null;
            for (Property<?> prop : state.getProperties()) {
                if (prop.getName().equals(entry.getKey())) {
                    match = prop;
                    break;
                }
            }
            if (match == null || !valueString(match, state).equals(want)) {
                return false;
            }
        }
        return true;
    }

    private static void collectVariant(ResourceManager manager, JsonElement variantEl,
                                       List<QuadSet> out, ResourceLocation owner) {
        if (variantEl == null) {
            return;
        }
        if (variantEl.isJsonArray()) {
            for (JsonElement element : variantEl.getAsJsonArray()) {
                collectVariant(manager, element, out, owner);
            }
            return;
        }
        if (!variantEl.isJsonObject()) {
            return;
        }
        JsonObject variant = variantEl.getAsJsonObject();
        JsonElement modelEl = variant.get("model");
        if (modelEl == null || !modelEl.isJsonPrimitive()) {
            return;
        }
        String modelSpec = modelEl.getAsString();
        JsonObject glowModel = readJson(manager, glowChildLocation(modelSpec));
        if (glowModel == null) {
            LOGGER.warn("HiveGlow: нет дочерней glow-модели для «{}» (блок {}) — ветка пропущена",
                    modelSpec, owner);
            return;
        }
        float yRotation = 0.0F;
        if (variant.has("y") && variant.get("y").isJsonPrimitive()) {
            try {
                yRotation = variant.get("y").getAsFloat();
            } catch (Exception ignored) {
                yRotation = 0.0F;
            }
        }
        QuadSet set = bake(glowModel, modelSpec, yRotation, owner);
        if (set != null) {
            out.add(set);
        }
    }

    /** carnis:block/pylon_base → carnis:models/block/pylon_base_glow.json */
    private static ResourceLocation glowChildLocation(String modelSpec) {
        int sep = modelSpec.indexOf(':');
        String namespace = sep > 0 ? modelSpec.substring(0, sep) : CarnisMod.MOD_ID;
        String path = sep > 0 ? modelSpec.substring(sep + 1) : modelSpec;
        if (path.startsWith("block/")) {
            path = path.substring("block/".length());
        }
        return new ResourceLocation(namespace, "models/block/" + path + "_glow.json");
    }

    // ------------------------------------------------------------------- bake

    /** Поворот элемента по оси Y (origin в пикселях 0..16, угол в градусах). */
    private record ElementRotation(double originX, double originY, double originZ, double angleDegrees) {
    }

    private static ElementRotation parseRotation(JsonObject element, String modelSpec) {
        JsonObject rotation = element.getAsJsonObject("rotation");
        if (rotation == null) {
            return new ElementRotation(0.0D, 0.0D, 0.0D, 0.0D);
        }
        String axis = rotation.has("axis") ? rotation.get("axis").getAsString() : "y";
        if (!"y".equals(axis)) {
            LOGGER.warn("HiveGlow: элемент с поворотом по оси «{}» в {} — не поддерживается, элемент пропущен",
                    axis, modelSpec);
            return null;
        }
        JsonArray origin = rotation.getAsJsonArray("origin");
        if (origin == null || origin.size() < 3) {
            LOGGER.warn("HiveGlow: rotation без origin в {} — элемент пропущен", modelSpec);
            return null;
        }
        double angle = rotation.has("angle") ? rotation.get("angle").getAsDouble() : 0.0D;
        return new ElementRotation(origin.get(0).getAsDouble(), origin.get(1).getAsDouble(),
                origin.get(2).getAsDouble(), angle);
    }

    private static QuadSet bake(JsonObject model, String modelSpec,
                                float blockYRotation, ResourceLocation owner) {
        JsonArray elements = model.getAsJsonArray("elements");
        if (elements == null) {
            LOGGER.warn("HiveGlow: модель {} без elements — свечение пропущено", modelSpec);
            return null;
        }
        List<float[]> quads = new ArrayList<>();
        ResourceLocation texture = null;
        for (JsonElement elementEl : elements) {
            if (!elementEl.isJsonObject()) {
                continue;
            }
            JsonObject element = elementEl.getAsJsonObject();
            ElementRotation rotation = parseRotation(element, modelSpec);
            if (rotation == null) {
                continue;
            }
            JsonArray from = element.getAsJsonArray("from");
            JsonArray to = element.getAsJsonArray("to");
            JsonObject faces = element.getAsJsonObject("faces");
            if (from == null || to == null || faces == null
                    || from.size() < 3 || to.size() < 3) {
                continue;
            }
            float x1 = from.get(0).getAsFloat() / BLOCK, y1 = from.get(1).getAsFloat() / BLOCK, z1 = from.get(2).getAsFloat() / BLOCK;
            float x2 = to.get(0).getAsFloat() / BLOCK, y2 = to.get(1).getAsFloat() / BLOCK, z2 = to.get(2).getAsFloat() / BLOCK;
            for (String faceName : FACES) {
                JsonElement faceEl = faces.get(faceName);
                if (faceEl == null || !faceEl.isJsonObject()) {
                    continue;
                }
                JsonObject face = faceEl.getAsJsonObject();
                JsonArray uv = face.getAsJsonArray("uv");
                if (uv == null || uv.size() < 4) {
                    LOGGER.warn("HiveGlow: грань {} без uv в {} — свечение ветки пропущено", faceName, modelSpec);
                    return null;
                }
                String texRef = face.has("texture") ? face.get("texture").getAsString() : "#all";
                ResourceLocation faceTex = resolveTexture(model, texRef, modelSpec);
                if (faceTex == null) {
                    LOGGER.warn("HiveGlow: грань {} не резолвит {} в {} — свечение ветки пропущено",
                            faceName, texRef, modelSpec);
                    return null;
                }
                if (texture == null) {
                    texture = faceTex;
                }
                float u1 = uv.get(0).getAsFloat() / TEX, v1 = uv.get(1).getAsFloat() / TEX;
                float u2 = uv.get(2).getAsFloat() / TEX, v2 = uv.get(3).getAsFloat() / TEX;
                quads.add(quad(faceName, x1, y1, z1, x2, y2, z2, u1, v1, u2, v2, rotation));
            }
        }
        float[][] baked = quads.toArray(new float[0][]);
        if (Math.abs(blockYRotation) > 1e-4F) {
            Rotations.rotateY(baked, blockYRotation, 0.5F, 0.5F);
        }
        if (baked.length > 0) {
            for (float[] quad : baked) {
                Rotations.offset(quad, OFFSET);
            }
        }
        return new QuadSet(texture == null
                ? new ResourceLocation(owner.getNamespace(), "textures/block/" + owner.getPath() + "_glowmask.png")
                : texture, baked);
    }

    private static ResourceLocation resolveTexture(JsonObject model, String texRef, String modelSpec) {
        String raw = texRef;
        if (raw.startsWith("#")) {
            JsonObject textures = model.getAsJsonObject("textures");
            if (textures == null) {
                return null;
            }
            JsonElement slot = textures.get(raw.substring(1));
            if (slot == null || !slot.isJsonPrimitive()) {
                return null;
            }
            raw = slot.getAsString();
        }
        int sep = raw.indexOf(':');
        String namespace = sep > 0 ? raw.substring(0, sep) : CarnisMod.MOD_ID;
        String path = sep > 0 ? raw.substring(sep + 1) : raw;
        if (path.startsWith("block/")) {
            path = path.substring("block/".length());
        }
        return new ResourceLocation(namespace, "textures/block/" + path + ".png");
    }

    /**
     * Квад грани. Порядок вершин и UV — та же конвенция, что в проверенном
     * {@code FleshBulbEmissiveBaker} (v от верхнего края, как у моделей
     * художника). Нормали — мировые (после поворотов элемента/блока).
     * Смещение наружу на +{@code OFFSET} — в {@code bake} после всех поворотов.
     */
    private static float[] quad(String face,
                                float x1, float y1, float z1,
                                float x2, float y2, float z2,
                                float u1, float v1, float u2, float v2,
                                ElementRotation rotation) {
        float[][] positions;
        double nx = 0.0D, ny = 0.0D, nz = 0.0D;
        switch (face) {
            case "up":
                positions = new float[][]{{x1, y2, z1}, {x1, y2, z2}, {x2, y2, z2}, {x2, y2, z1}};
                ny = 1.0D;
                break;
            case "down":
                positions = new float[][]{{x1, y1, z2}, {x1, y1, z1}, {x2, y1, z1}, {x2, y1, z2}};
                ny = -1.0D;
                break;
            case "north":
                positions = new float[][]{{x2, y2, z1}, {x2, y1, z1}, {x1, y1, z1}, {x1, y2, z1}};
                nz = -1.0D;
                break;
            case "south":
                positions = new float[][]{{x1, y2, z2}, {x1, y1, z2}, {x2, y1, z2}, {x2, y2, z2}};
                nz = 1.0D;
                break;
            case "east":
                positions = new float[][]{{x2, y2, z2}, {x2, y1, z2}, {x2, y1, z1}, {x2, y2, z1}};
                nx = 1.0D;
                break;
            default: // west
                positions = new float[][]{{x1, y2, z1}, {x1, y1, z1}, {x1, y1, z2}, {x1, y2, z2}};
                nx = -1.0D;
                break;
        }
        // Поворот ЭЛЕМЕНТА — раньше, чем поворот варианта (bake).
        float ox = (float) (rotation.originX() / BLOCK), oz = (float) (rotation.originZ() / BLOCK);
        float nxF = (float) nx, nyF = (float) ny, nzF = (float) nz;
        if (Math.abs(rotation.angleDegrees()) > 1e-6D) {
            double radians = Math.toRadians(rotation.angleDegrees());
            double cos = Math.cos(radians), sin = Math.sin(radians);
            for (float[] vertex : positions) {
                double px = vertex[0] - ox, pz = vertex[2] - oz;
                vertex[0] = (float) (ox + px * cos - pz * sin);
                vertex[2] = (float) (oz + px * sin + pz * cos);
            }
            double rx = nxF * cos - nzF * sin;
            double rz = nxF * sin + nzF * cos;
            nxF = (float) rx;
            nzF = (float) rz;
        }
        float[] uv = {u1, v1, u1, v2, u2, v2, u2, v1};
        float[] quad = new float[23];
        for (int i = 0; i < 4; i++) {
            int b = i * 5;
            quad[b] = positions[i][0];
            quad[b + 1] = positions[i][1];
            quad[b + 2] = positions[i][2];
            quad[b + 3] = uv[i * 2];
            quad[b + 4] = uv[i * 2 + 1];
        }
        quad[20] = nxF;
        quad[21] = nyF;
        quad[22] = nzF;
        return quad;
    }

    /** Вращение вокруг вертикальной оси (y) в конвенции blockstate: +90° шлёт север на восток. */
    private static final class Rotations {
        private static void rotateY(float[][] quads, double degrees, float originX, float originZ) {
            double radians = Math.toRadians(degrees);
            double cos = Math.cos(radians), sin = Math.sin(radians);
            for (float[] quad : quads) {
                for (int i = 0; i < 20; i += 5) {
                    float px = quad[i] - originX, pz = quad[i + 2] - originZ;
                    quad[i] = (float) (originX + px * cos - pz * sin);
                    quad[i + 2] = (float) (originZ + px * sin + pz * cos);
                }
                float nx = quad[20], nz = quad[22];
                quad[20] = (float) (nx * cos - nz * sin);
                quad[22] = (float) (nx * sin + nz * cos);
            }
        }

        private static void offset(float[] quad, float amount) {
            float nx = quad[20], ny = quad[21], nz = quad[22];
            for (int i = 0; i < 20; i += 5) {
                quad[i] += nx * amount;
                quad[i + 1] += ny * amount;
                quad[i + 2] += nz * amount;
            }
        }
    }

    // ------------------------------------------------------------------ io

    private static JsonObject readJson(ResourceManager manager, ResourceLocation location) {
        try {
            java.util.Optional<Resource> resource = manager.getResource(location);
            if (resource.isEmpty()) {
                return null;
            }
            try (Reader reader = new InputStreamReader(resource.get().open(), StandardCharsets.UTF_8)) {
                return JsonParser.parseReader(reader).getAsJsonObject();
            }
        } catch (Exception e) {
            LOGGER.warn("HiveGlow: не читается {}: {}", location, e.toString());
            return null;
        }
    }
}
