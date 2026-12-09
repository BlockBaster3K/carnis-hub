package net.minecraft.nbt;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
public class CompoundTag extends Tag {
    private static final long serialVersionUID = 1L;
    private final Map<String,Object> values = new HashMap<>();
    public void remove(String k) { values.remove(k); }
    public boolean contains(String k) { return values.containsKey(k); }
    public boolean contains(String k, int type) {
        Object o = values.get(k);
        return switch (type) { case TAG_BYTE -> o instanceof Boolean; case TAG_INT -> o instanceof Integer; case TAG_LONG -> o instanceof Long;
            case TAG_STRING -> o instanceof String; case TAG_LIST -> o instanceof ListTag; case TAG_COMPOUND -> o instanceof CompoundTag; default -> false; };
    }
    public int getInt(String k) { return (Integer) values.getOrDefault(k, 0); }
    public long getLong(String k) { return (Long) values.get(k); }
    public boolean getBoolean(String k) { return Boolean.TRUE.equals(values.get(k)); }
    public void putBoolean(String k, boolean v) { values.put(k, v); }
    public void putString(String k, String v) { values.put(k, v); }
    public String getString(String k) { return (String) values.get(k); }
    public void putInt(String k, int v) { values.put(k, v); }
    public void putLong(String k, long v) { values.put(k, v); }
    private static final class UuidTag extends Tag {
        private static final long serialVersionUID = 1L;
        final UUID value;
        UuidTag(UUID value) { this.value = value; }
        @Override public Tag copy() { return new UuidTag(value); }
    }
    public void putUUID(String k, UUID v) { values.put(k, new UuidTag(v)); }
    public boolean hasUUID(String k) { return values.get(k) instanceof UuidTag; }
    public UUID getUUID(String k) { return ((UuidTag) values.get(k)).value; }
    public void put(String k, Tag value) { values.put(k, value); }
    public CompoundTag getCompound(String k) { return values.get(k) instanceof CompoundTag c ? c : new CompoundTag(); }
    public Tag get(String k) { return (Tag) values.get(k); }
    public ListTag getList(String k, int type) { return values.get(k) instanceof ListTag l ? l : new ListTag(); }
}
