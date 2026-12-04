package net.minecraft.server;
import java.nio.file.Path;
import net.minecraft.world.level.storage.LevelResource;
public class MinecraftServer {
    private final Path root;
    public static final class PlayerList { public final java.util.Map<java.util.UUID,net.minecraft.server.level.ServerPlayer> players=new java.util.HashMap<>(); public net.minecraft.server.level.ServerPlayer getPlayer(java.util.UUID id){return players.get(id);} }
    public final PlayerList testPlayerList=new PlayerList();
    public PlayerList getPlayerList(){return testPlayerList;}
    public boolean sameThread = true;
    public int testTickCount; public final java.util.List<net.minecraft.server.level.ServerLevel> testLevels = new java.util.ArrayList<>();
    public int getTickCount() { return testTickCount; } public java.util.List<net.minecraft.server.level.ServerLevel> getAllLevels() { return testLevels; }
    public MinecraftServer(Path root) { this.root = root; }
    public boolean isSameThread() { return sameThread; }
    public Path getWorldPath(LevelResource ignored) { return root; }
}
