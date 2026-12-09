# Проверка дерева Java мода настоящим javac («шапочный» конвейер)

В среде нет ни `javac`, ни Gradle, поэтому дерево мода проверяется компилятором **teavm-javac**
(`@live-codes/java-wasm` 0.1.0 — настоящий javac, собранный в WebAssembly и запущенный в Node)
против «шапочных» заглушек: из реальных исходников MC 1.20.1 / Forge 47.4.0 / библиотек / JDK
остаются только объявления и сигнатуры, тела методов заменяются на
`throw new UnsupportedOperationException();`.

Так проверяются синтаксис, разрешение имён, типы, обобщения, перегрузки, `throws`,
модификаторы доступа и контракты интерфейсов во всех файлах мода — против настоящих сигнатур
зависимостей. Поведение в игре, миксины, рефмапы и сборка ForgeGradle так не проверяются.

## Состав

| файл | что делает |
|---|---|
| `javalex.py` | лексер Java и операции над токенами |
| `gen_headers.py` | «шапочки» из реальных исходников + `refs.json` (объявления, ссылки на типы) |
| `hdr_tool.py` | `plan`: индекс типов, замыкание, заглушки, переименования; `emit`: переписанные шапочки, заглушки JRE, копия мода |
| `jre_stub.py`, `jimage.py` | заглушки классов JDK по class-файлам JRE 17 (разбор `lib/modules`) |
| `fix_abstract.py` | автоправки шапочек classpath по диагностике javac (мод не трогает) |
| `hdr_compile.js` | запуск javac-wasm в Node: `--files --jar --save-jar --out --label --shuffle --drop` |
| `run_hdr.sh` | полный прогон: шапочки → план → emit → этап 1 (+ до 8 раундов автоправок) → jar → этап 2 |
| `run_probe.sh` | контрольный прогон: дерево мода + заведомо сломанный `ZzzProbe.java` против jar этапа 1 |
| `sdk_supers.py` | разбор SDK teavm-javac → `sdk_classes.json`, `sdk_supers.json`, `sdk_methods.json` |
| `fetch_jdk.py`, `fetch_jdk_closure.py` | докачка исходников JDK 17 (`openjdk/jdk`, `jdk-17+35`) |
| `layers.txt` | слои исходников в порядке приоритета |
| `manual_src/` | четыре файла, которых нет в слоях: `Dist`, `OnlyIn`, `LogUtils`, `ObjectArrayList` |
| `sdk_classes.json`, `sdk_supers.json`, `sdk_methods.json`, `java_lang.json` | сведения о SDK и список классов `java.lang` |

## Запуск

```bash
./run_hdr.sh /tmp/work/p7_tree/src/main/java tree full   # дерево P7: этап 1 (classpath) + этап 2 (мод)
./run_hdr.sh /tmp/work/p7_ref/src/main/java  ref  full   # дерево P6 (эталон)
./run_probe.sh /tmp/work/p7_probe_javac/src/main/java tree   # проба: ожидаются 3 ошибки в ZzzProbe.java
```

`full` пересобирает шапочки заново (≈ 4 мин на дерево), `fast` берёт готовые `hdr/`.

## Что нужно для воспроизведения

Скрипты рассчитаны на рабочий каталог `/tmp/work` и пути из `layers.txt`.

1. **Компилятор:** `npm pack @live-codes/java-wasm@0.1.0`, распаковать в `/tmp/npmjava` — нужны
   `package/dist/teavm/{compiler.wasm,compiler.wasm-runtime.js,compile-classlib-teavm.bin,runtime-classlib-teavm.bin}`.
2. **Node** ≥ 18 (проверено на 22.22.3), Python 3.10+.
3. **Исходники зависимостей** — слои из `layers.txt`: MC 1.20.1 + Forge 47.4.0 (mapped official),
   FML, ForgeSPI 6.0, EventBus 6.2.x, GeckoLib, Curios, SmartBrainLib, gson, brigadier, log4j-api,
   slf4j-api, JOML, Mixin, guava 32.1.2, DataFixerUpper, asm-typetools, Authlib, lwjgl3,
   commons-lang/io, java-annotations, modlauncher, securejarhandler, bootstraplauncher.
4. **Исходники JDK 17** — `fetch_jdk.py` / `fetch_jdk_closure.py` (158 файлов в `/tmp/jdksrc2`).
5. **Class-файлы JRE 17** — `pip install --target /tmp/jdk4py jdk4py==17.0.9.2`, затем
   `python3 jimage.py /tmp/jdk4py/jdk4py/java-runtime/lib/modules /tmp/work/jre_cls --names /tmp/work/jre_names.json`.
6. **Сведения о SDK** — `python3 sdk_supers.py /tmp/work/sdk.bin` (либо готовые JSON из этого каталога).

## Особенности

- Компилятор печатает не больше 100 диагностик за запуск; для широкой выборки в `hdr_compile.js`
  есть `--shuffle SEED`.
- В SDK teavm-javac нет части API JDK 17. Недостающие классы берутся из настоящих class-файлов
  JRE (`carnisjdk.*`), а два пробела закрыты явно: `java.util.UUID` заменяется полной заглушкой
  JRE (`--sdkstub java.util.UUID`: в SDK нет `Comparable`, `nameUUIDFromBytes`,
  `getLeastSignificantBits`), а `Long.hashCode(long)` в копии мода переписывается в
  `Long.valueOf(x).hashCode()` (`sdk_gap_fixes` в `hdr_tool.py`). Исходники мода при этом не меняются.
- `fix_abstract.py` правит только шапочки и заглушки classpath: добавляет недостающие методы
  (`reversed`, `iterator`, `newFileSystem`), снимает лишние `throws`, меняет тип результата,
  добавляет `throws` для неявного `super()`.
