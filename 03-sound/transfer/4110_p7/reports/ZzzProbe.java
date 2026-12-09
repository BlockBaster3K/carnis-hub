package com.carnis.zzz;

import java.util.ArrayList;
import java.util.List;

public class ZzzProbe {
    public static int a = "строка";
    public static void b() { UndefinedType x = null; }
    public static void c() { List<String> l = new ArrayList<>(); l.noSuchMethod(); }
}
