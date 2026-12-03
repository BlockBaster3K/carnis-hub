package com.carnis.mod.client.renderer;

import com.carnis.mod.CarnisMod;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import net.minecraft.client.Minecraft;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.Resource;
import net.minecraft.server.packs.resources.ResourceManager;

import java.io.InputStreamReader;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;

/**
 * Циан-шов Луковицы (§3.16 мастер-оверхолла), 2026-11-29: квады теперь БАКУТСЯ
 * В РАНТАЙМЕ из тех же JSON-моделей, которые игра запекает для самого блока
 * (blockstate → model). Раньше таблица {@link FleshBulbEmissiveGeometry} была
 * ручной копией моделей художника — при любой замене модели шов «отставал» от
 * блока (плавающий циан-«плюс» отдельно от луковицы). Теперь шов совпадает с
 * моделью по построению: те же элементы, те же фейсы, смещение +0.0025 наружу
 * (как в прежней схеме). Floor UV нормализованы к шкале модели 0..16,
 * а старый потолочный JSON продолжает использовать UV в пикселях 32×32.
 *
 * <p>Берётся именно та модель, на которую ссылается блокстейт для текущей
 * комбинации {@code hanging}/{@code pulsing} — поэтому шов совпадает и с
 * пульсирующим вариантом модели художника, если он назначен.
 *
 * <p>При любой ошибке (модель/блокстейт не читается, элемент содержит
 * {@code rotation}, некорректный uv) — откат на встроенные таблицы
 * {@link FleshBulbEmissiveGeometry} (они байт-в-байт совпадали с моделями
 * пакета на 2026-11-29). Откат логируется один раз.
 */
public final class FleshBulbEmissiveBaker {
    private static final org.slf4j.Logger LOGGER = CarnisMod.LOGGER;
    private static final float OFFSET = 0.0025F;
    private static final float BLOCK = 16.0F;
    private static final float LEGACY_HANG_UV = 32.0F;
    private static final float FLOOR_MODEL_UV = 16.0F;
    private static final String[] FACES = {"up", "down", "north", "south", "east", "west"};

    private static final ResourceLocation EMISSIVE_HANG =
            new ResourceLocation(CarnisMod.MOD_ID, "textures/block/flesh_bulb_e.png");
    private static final ResourceLocation EMISSIVE_FLOOR =
            new ResourceLocation(CarnisMod.MOD_ID, "textures/block/flesh_bulb_e.png");

    /** Оба варианта используют утверждённую циан-маску с крестом. */
    public static ResourceLocation emissiveTexture(boolean hanging) {
        return hanging ? EMISSIVE_HANG : EMISSIVE_FLOOR;
    }

    private static ResourceManager cachedManager;
    private static boolean resolved;
    private static float[][] hanging;
    private static float[][] hangingPulsing;
    private static float[][] floor;
    private static float[][] floorPulsing;

    private FleshBulbEmissiveBaker() {
    }

    /** Квады эмиссив-шва для текущего состояния луковицы. Никогда не null. */
    public static float[][] quads(boolean hangingValue, boolean pulsing) {
        ResourceManager manager = Minecraft.getInstance().getResourceManager();
        if (cachedManager != manager) {
            cachedManager = manager;
            resolved = false;
        }
        if (!resolved) {
            resolve(manager);
        }
        if (hangingValue) {
            return pulsing && hangingPulsing != null ? hangingPulsing : hanging;
        }
        return pulsing && floorPulsing != null ? floorPulsing : floor;
    }

    private static void resolve(ResourceManager manager) {
        JsonObject blockstate = readJson(manager, new ResourceLocation(CarnisMod.MOD_ID, "blockstates/flesh_bulb.json"));
        String hangModel = modelFor(blockstate, true, false);
        String hangPulseModel = modelFor(blockstate, true, true);
        String floorModel = modelFor(blockstate, false, false);
        String floorPulseModel = modelFor(blockstate, false, true);

        float[][] bakedHang = bake(manager, hangModel, LEGACY_HANG_UV);
        float[][] bakedHangPulse = bake(manager, hangPulseModel, LEGACY_HANG_UV);
        float[][] bakedFloor = bake(manager, floorModel, FLOOR_MODEL_UV);
        float[][] bakedFloorPulse = bake(manager, floorPulseModel, FLOOR_MODEL_UV);

        hanging = bakedHang != null ? bakedHang : FleshBulbEmissiveGeometry.HANGING;
        floor = bakedFloor != null ? bakedFloor : FleshBulbEmissiveGeometry.FLOOR;
        // Пульсирующая модель может отсутствовать в пакете — тогда шов берём
        // с базовой модели (она гарантированно существует, иначе ванилла
        // вообще не запечёт блок).
        hangingPulsing = bakedHangPulse != null ? bakedHangPulse : hanging;
        floorPulsing = bakedFloorPulse != null ? bakedFloorPulse : floor;

        if (bakedHang == null || bakedFloor == null || bakedHangPulse == null || bakedFloorPulse == null) {
            LOGGER.warn("FleshBulb emissive: не удалось запечь часть моделей из ресурсов "
                    + "(hanging={}, hangingPulsing={}, floor={}, floorPulsing={}) — используется встроенная таблица. "
                    + "Проверьте models/block/flesh_bulb*.json и blockstates/flesh_bulb.json.",
                    bakedHang != null, bakedHangPulse != null, bakedFloor != null, bakedFloorPulse != null);
        }
        resolved = true;
    }

    private static JsonObject readJson(ResourceManager manager, ResourceLocation location) {
        try {
            Optional<Resource> resource = manager.getResource(location);
            if (resource.isEmpty()) {
                return null;
            }
            try (Reader reader = new InputStreamReader(resource.get().open(), StandardCharsets.UTF_8)) {
                return JsonParser.parseReader(reader).getAsJsonObject();
            }
        } catch (Exception e) {
            LOGGER.warn("FleshBulb emissive: не читается {}: {}", location, e.toString());
            return null;
        }
    }

    private static String modelFor(JsonObject blockstate, boolean hangingValue, boolean pulsing) {
        if (blockstate == null) {
            return null;
        }
        try {
            JsonObject variants = blockstate.getAsJsonObject("variants");
            if (variants == null) {
                return null;
            }
            JsonElement variant = variants.get("hanging=" + hangingValue + ",pulsing=" + pulsing);
            if (variant == null || !variant.isJsonObject()) {
                return null;
            }
            JsonElement model = variant.getAsJsonObject().get("model");
            return model == null ? null : model.getAsString();
        } catch (Exception e) {
            LOGGER.warn("FleshBulb emissive: не разобран вариант hanging={},pulsing={}: {}",
                    hangingValue, pulsing, e.toString());
            return null;
        }
    }

    private static float[][] bake(ResourceManager manager, String modelSpec, float uvScale) {
        if (modelSpec == null) {
            return null;
        }
        int separator = modelSpec.indexOf(':');
        if (separator <= 0 || separator == modelSpec.length() - 1) {
            LOGGER.warn("FleshBulb emissive: некорректная ссылка на модель «{}»", modelSpec);
            return null;
        }
        String namespace = modelSpec.substring(0, separator);
        String path = modelSpec.substring(separator + 1);
        JsonObject model = readJson(manager, new ResourceLocation(namespace, "models/" + path + ".json"));
        if (model == null) {
            return null;
        }
        JsonArray elements = model.getAsJsonArray("elements");
        if (elements == null) {
            return null;
        }
        List<float[]> quads = new ArrayList<>();
        for (JsonElement elementElement : elements) {
            JsonObject element = elementElement.getAsJsonObject();
            if (element.has("rotation")) {
                // Модели художника — плоские боксы; если вдруг появится поворот,
                // не рискуем рисовать шов «на глаз» — откатываемся на таблицу.
                LOGGER.warn("FleshBulb emissive: элемент с rotation в {} — откат на встроенную таблицу", modelSpec);
                return null;
            }
            JsonArray from = element.getAsJsonArray("from");
            JsonArray to = element.getAsJsonArray("to");
            JsonObject faces = element.getAsJsonObject("faces");
            if (from == null || to == null || faces == null) {
                return null;
            }
            float x1 = from.get(0).getAsFloat() / BLOCK;
            float y1 = from.get(1).getAsFloat() / BLOCK;
            float z1 = from.get(2).getAsFloat() / BLOCK;
            float x2 = to.get(0).getAsFloat() / BLOCK;
            float y2 = to.get(1).getAsFloat() / BLOCK;
            float z2 = to.get(2).getAsFloat() / BLOCK;
            for (String faceName : FACES) {
                JsonElement faceElement = faces.get(faceName);
                if (faceElement == null) {
                    continue;
                }
                JsonArray uv = faceElement.getAsJsonObject().getAsJsonArray("uv");
                if (uv == null || uv.size() < 4) {
                    return null;
                }
                float u1 = uv.get(0).getAsFloat() / uvScale;
                float v1 = uv.get(1).getAsFloat() / uvScale;
                float u2 = uv.get(2).getAsFloat() / uvScale;
                float v2 = uv.get(3).getAsFloat() / uvScale;
                quads.add(quad(faceName, x1, y1, z1, x2, y2, z2, u1, v1, u2, v2));
            }
        }
        return quads.toArray(new float[0][]);
    }

    /**
     * Порядок вершин и UV — конфигурация, байт-в-байт совпадающая с моделями
     * художника (проверено 2026-11-29 регенерацией таблиц):
     * фейс «up»: против часовой снаружи, u→+x, v→+z; «north» и «east»: u идёт
     * от дальнего края к ближнему; «south»/«west»/«up»/«down» — u по +x (+z);
     * v у всех боковых с «v1 сверху» (y2). UV-квадры [u1,v1],[u1,v2],[u2,v2],[u2,v1].
     */
    private static float[] quad(String face,
                                float x1, float y1, float z1,
                                float x2, float y2, float z2,
                                float u1, float v1, float u2, float v2) {
        float[][] positions;
        float nx = 0.0F, ny = 0.0F, nz = 0.0F;
        switch (face) {
            case "up":
                positions = new float[][]{{x1, y2, z1}, {x1, y2, z2}, {x2, y2, z2}, {x2, y2, z1}};
                ny = 1.0F;
                break;
            case "down":
                positions = new float[][]{{x1, y1, z2}, {x1, y1, z1}, {x2, y1, z1}, {x2, y1, z2}};
                ny = -1.0F;
                break;
            case "north":
                positions = new float[][]{{x2, y2, z1}, {x2, y1, z1}, {x1, y1, z1}, {x1, y2, z1}};
                nz = -1.0F;
                break;
            case "south":
                positions = new float[][]{{x1, y2, z2}, {x1, y1, z2}, {x2, y1, z2}, {x2, y2, z2}};
                nz = 1.0F;
                break;
            case "east":
                positions = new float[][]{{x2, y2, z2}, {x2, y1, z2}, {x2, y1, z1}, {x2, y2, z1}};
                nx = 1.0F;
                break;
            default: // west
                positions = new float[][]{{x1, y2, z1}, {x1, y1, z1}, {x1, y1, z2}, {x1, y2, z2}};
                nx = -1.0F;
                break;
        }
        float ox = nx * OFFSET, oy = ny * OFFSET, oz = nz * OFFSET;
        float[] uv = {u1, v1, u1, v2, u2, v2, u2, v1};
        float[] quad = new float[23];
        for (int i = 0; i < 4; i++) {
            int b = i * 5;
            quad[b] = positions[i][0] + ox;
            quad[b + 1] = positions[i][1] + oy;
            quad[b + 2] = positions[i][2] + oz;
            quad[b + 3] = uv[i * 2];
            quad[b + 4] = uv[i * 2 + 1];
        }
        quad[20] = nx;
        quad[21] = ny;
        quad[22] = nz;
        return quad;
    }
}
