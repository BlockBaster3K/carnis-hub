package it.unimi.dsi.fastutil.objects;

import java.io.Serializable;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Comparator;
import java.util.RandomAccess;
import java.util.function.Predicate;
import java.util.function.UnaryOperator;

/**
 * Ручная заглушка по сигнатурам fastutil 8.5.12: в репозитории fastutil исходники
 * генерируются из шаблонов (.drv), готовых .java нет. Нужна модулю ради
 * ObjectArrayList.of(...) и как тип в сигнатурах SmartBrainLib.
 */
public class ObjectArrayList<K> extends ArrayList<K> implements RandomAccess, Cloneable, Serializable {
    public ObjectArrayList() { super(); }
    public ObjectArrayList(int expectedSize) { super(expectedSize); }
    public ObjectArrayList(Collection<? extends K> c) { super(c); }
    public ObjectArrayList(K[] a) { super(java.util.Arrays.asList(a)); }
    public ObjectArrayList(ObjectArrayList<? extends K> l) { super(l); }

    @SafeVarargs
    public static <K> ObjectArrayList<K> of(K... a) {
        ObjectArrayList<K> r = new ObjectArrayList<>(a.length);
        for (K k : a) r.add(k);
        return r;
    }

    public static <K> ObjectArrayList<K> of(K e0) {
        ObjectArrayList<K> r = new ObjectArrayList<>(1);
        r.add(e0);
        return r;
    }

    public void trim() { }
    public void trim(int n) { }
    public void grow(int n) { }
    public void size(int n) { }
    public K[] elements() { return null; }
    public ObjectArrayList<K> clone() { return this; }
    public void sort(Comparator<? super K> c) { super.sort(c); }
    public boolean removeIf(Predicate<? super K> filter) { return super.removeIf(filter); }
    public void replaceAll(UnaryOperator<K> operator) { super.replaceAll(operator); }
}
