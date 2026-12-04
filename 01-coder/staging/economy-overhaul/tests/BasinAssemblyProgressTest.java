import com.carnis.mod.economy.BasinAssemblyProgress;
import net.minecraft.nbt.CompoundTag;
public final class BasinAssemblyProgressTest {
    static void check(boolean v, String m) { if (!v) throw new AssertionError(m); }
    public static void main(String[] args) {
        var p = new BasinAssemblyProgress();
        check(p.notePrey() == 1 && p.notePrey() == 2 && p.notePrey() == 3 && p.notePrey() == 3, "bounded prey");
        check(p.noteType("a") == 1 && p.noteType("a") == 1 && p.noteType("b") == 2
                && p.noteType("c") == 3 && p.noteType("d") == 4 && p.noteType("e") == 4, "distinct bounded types");
        var stored = p.write(); var restored = BasinAssemblyProgress.read(stored);
        check(restored.isValid() && restored.preyCount() == 3 && restored.typeCount() == 4, "persist all progress");
        // Failed/poor spawn does not invoke reset; a later victim sees the preserved progress.
        check(restored.notePrey() == 3 && restored.typeCount() == 4, "no reset when attempt skipped");
        check(restored.reset() && restored.preyCount() == 0 && restored.typeCount() == 0, "success reset");
        stored.putInt("Prey", -1); var invalid = BasinAssemblyProgress.read(stored);
        check(!invalid.isValid() && invalid.notePrey() == -1 && !invalid.reset(), "corruption quarantined");
        check(!BasinAssemblyProgress.read(invalid.write()).isValid(), "quarantine persists");
        CompoundTag duplicate = new CompoundTag(); duplicate.putInt("Prey", 0); duplicate.putInt("TypeCount", 2);
        duplicate.putString("Type0", "x"); duplicate.putString("Type1", "x");
        check(!BasinAssemblyProgress.read(duplicate).isValid(), "duplicate types rejected");
        check(new BasinAssemblyProgress().noteType("x".repeat(257)) == -1, "bounded key length");
        System.out.println("BasinAssemblyProgressTest: PASS (fake NBT, no world-save atomicity)");
    }
}
