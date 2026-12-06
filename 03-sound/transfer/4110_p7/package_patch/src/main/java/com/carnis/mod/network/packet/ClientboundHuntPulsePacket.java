package com.carnis.mod.network.packet;

import com.carnis.mod.client.sound.HiveAmbientSoundHandler;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.network.NetworkDirection;
import net.minecraftforge.network.NetworkEvent;

import java.util.function.Supplier;

/**
 * Пакет 7 «Дальнее»: пульс погони. Пока рой преследует игрока, сервер шлёт пакет не чаще
 * раза в полсекунды; {@code nearest} — расстояние до ближайшего охотника в блоках (громкость
 * слоя охоты). Клиент гасит слой сам, если пакетов нет дольше двух секунд.
 */
public record ClientboundHuntPulsePacket(float nearest) {
    private static final float MAX_NEAREST = 64.0F;

    public ClientboundHuntPulsePacket {
        if (!Float.isFinite(nearest)) {
            nearest = MAX_NEAREST;
        } else {
            nearest = Math.max(0.0F, Math.min(MAX_NEAREST, nearest));
        }
    }

    public static void encode(ClientboundHuntPulsePacket packet, FriendlyByteBuf buffer) {
        buffer.writeFloat(packet.nearest());
    }

    public static ClientboundHuntPulsePacket decode(FriendlyByteBuf buffer) {
        return new ClientboundHuntPulsePacket(buffer.readFloat());
    }

    public static void handle(
            ClientboundHuntPulsePacket packet,
            Supplier<NetworkEvent.Context> contextSupplier
    ) {
        NetworkEvent.Context context = contextSupplier.get();

        if (context.getDirection() != NetworkDirection.PLAY_TO_CLIENT) {
            context.setPacketHandled(true);
            return;
        }

        DistExecutor.unsafeRunWhenOn(
                Dist.CLIENT,
                () -> () -> HiveAmbientSoundHandler.onHuntPulse(packet.nearest())
        );

        context.setPacketHandled(true);
    }
}
