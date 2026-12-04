package com.carnis.mod.economy;

import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.Tag;
import java.util.ArrayList;
import java.util.List;

/** Bounded assembly progress tied to one physical basin anchor. Server thread only. */
public final class BasinAssemblyProgress {
    public static final int MAX_PREY = 3, MAX_TYPES = 4, MAX_KEY_LENGTH = 256;
    private int prey;
    private final List<String> types = new ArrayList<>();
    private boolean valid = true;
    public boolean isValid() { return valid; }
    public int preyCount() { return prey; }
    public int typeCount() { return types.size(); }
    public int notePrey() {
        if (!valid) return -1;
        if (prey < MAX_PREY) prey++;
        return prey;
    }
    public int noteType(String type) {
        if (!valid || type == null || type.isEmpty() || type.length() > MAX_KEY_LENGTH) return -1;
        if (!types.contains(type) && types.size() < MAX_TYPES) types.add(type);
        return types.size();
    }
    public boolean reset() {
        if (!valid) return false;
        prey = 0; types.clear(); return true;
    }
    public CompoundTag write() {
        CompoundTag tag = new CompoundTag();
        if (!valid) { tag.putString("Invalid", "quarantined"); return tag; }
        tag.putInt("Prey", prey); tag.putInt("TypeCount", types.size());
        for (int i = 0; i < types.size(); i++) tag.putString("Type" + i, types.get(i));
        return tag;
    }
    public static BasinAssemblyProgress read(CompoundTag tag) {
        BasinAssemblyProgress progress = new BasinAssemblyProgress();
        if (tag.contains("Invalid") || !tag.contains("Prey", Tag.TAG_INT) || !tag.contains("TypeCount", Tag.TAG_INT)) {
            progress.valid = false; return progress;
        }
        int prey = tag.getInt("Prey"), count = tag.getInt("TypeCount");
        if (prey < 0 || prey > MAX_PREY || count < 0 || count > MAX_TYPES) { progress.valid = false; return progress; }
        progress.prey = prey;
        for (int i = 0; i < count; i++) {
            if (!tag.contains("Type" + i, Tag.TAG_STRING)) { progress.valid = false; return progress; }
            String key = tag.getString("Type" + i);
            if (key.isEmpty() || key.length() > MAX_KEY_LENGTH || progress.types.contains(key)) { progress.valid = false; return progress; }
            progress.types.add(key);
        }
        return progress;
    }
    public static BasinAssemblyProgress invalid() { BasinAssemblyProgress p = new BasinAssemblyProgress(); p.valid = false; return p; }
}
