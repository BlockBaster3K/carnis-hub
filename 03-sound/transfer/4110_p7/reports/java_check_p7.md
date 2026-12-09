# Проверка дерева Java Пакета 7 настоящим javac

Дата: 2026-12-03 (повтор 2026-12-09). Среда: Node 22.22.3, teavm-javac (`@live-codes/java-wasm`
0.1.0), JRE 17.0.9, исходники JDK `jdk-17+35`. Скрипты конвейера — `03-sound/scripts/java_check/`.
2026-12-09 дерево P7 пересобрано (тексты трёх субтитров и комментарий в `CarnisSoundTypes.java`),
прогоны P7 `full` и пробы повторены — результат тот же.

## Итог

| прогон | что компилировалось | файлов | ошибок | классов |
|---|---|---|---|---|
| P7, этап 1 | classpath: шапочки + заглушки | 6829 (15,1 МБ) | **0** | 10 528, jar 9 107 281 Б |
| P7, этап 2 | дерево мода против jar | 457 (1,9 МБ) | **0** | 566 |
| проба | дерево мода + `ZzzProbe.java` | 458 | **3** (все в `ZzzProbe.java`, строки 7, 8, 9) | — |
| P6, этап 1 | classpath (эталон) | 6829 | **0** | 10 528 |
| P6, этап 2 | дерево мода P6 | 456 | **0** | 565 |

Дерево P7 — 457 файлов `src/main/java` (P6 — 456, плюс `ClientboundHuntPulsePacket.java`).
Время: P7 `full` 3 мин 30 с (повтор 2026-12-09), P6 `full` 3 мин 25 с, проба 35 с.

Сырые выводы: `java_check_stage1_tree.json`, `java_check_stage2_tree.json`,
`java_check_stage2_probe.json`, `java_check_stage1_ref.json`, `java_check_stage2_ref.json`,
журналы `java_check_run_tree.txt`, `java_check_run_ref.txt`, `java_check_probe.txt`.

## Что именно проверено

Настоящий javac компилирует все 457 файлов мода против сигнатур реальных зависимостей:
MC 1.20.1 + Forge 47.4.0 (mapped official), FML, ForgeSPI, EventBus, GeckoLib, Curios,
SmartBrainLib, gson, brigadier, log4j-api, slf4j-api, JOML, Mixin, guava, DataFixerUpper,
asm-typetools, Authlib, lwjgl3, commons-lang/io, modlauncher, securejarhandler,
bootstraplauncher и JDK 17. Проверяются синтаксис, разрешение имён, типы, обобщения,
перегрузки, `throws`, модификаторы доступа, контракты интерфейсов и абстрактных классов.

Подготовка classpath:

- `gen_headers.py` — 8753 «шапочки» из реальных исходников (ошибок разбора 0, пропущено 14:
  дубликаты слоёв и классы JRE внутри библиотек);
- `hdr_tool.py plan` — замыкание 6128 файлов, заглушки 785 (702 верхнего уровня),
  переименований 782 (в компиляторе имя файла = простое имя класса);
- `hdr_tool.py emit` — 7286 файлов: мод 457, заглушки 785, шапочки 6128;
- три раунда автоправок шапочек по диагностике (мод не трогается) — `java_check_fixes_tree.json`.

## Проба: компилятор действительно проверяет файлы мода

В копию дерева добавлен `ZzzProbe.java` (`reports/ZzzProbe.java`) с тремя намеренными ошибками.
Получены ровно три ошибки и только в нём:

```
ZzzProbe.java:7: incompatible types: java.lang.String cannot be converted to int
ZzzProbe.java:8: cannot find symbol  symbol: class UndefinedType
ZzzProbe.java:9: cannot find symbol  symbol: method noSuchMethod()
```

Остальные 457 файлов в этом прогоне ошибок не дали.

## Эталон P6

Дерево P6 проходит тот же конвейер без ошибок. P7 отличается от P6 семью изменёнными файлами
и одним новым (`ClientboundHuntPulsePacket.java`) — 566 классов против 565.

## Автоправки шапочек (classpath, не мод)

| раунд | правка | где |
|---|---|---|
| 1 | снят лишний `throws IOException` | `carnisjdk.java.nio.channels.FileChannel.position()`, `cpw.mods.cl.JarModuleFinder.JarModuleReader.close()` |
| 1 | добавлен `reversed()` | `Maps.SortedAsMapView`, `Maps.TransformedEntriesSortedMap`, `Maps.FilteredEntrySortedMap`, `AbstractMapBasedMultimap.SortedAsMap` |
| 1 | добавлен `iterator()` | `cpw.mods.niofs.union.UnionPath`, `LinkFSPath` |
| 1 | добавлен `newFileSystem(Path, Map)` | `LinkFSProvider` |
| 2 | тип результата `reversed()` → `NavigableMap<…>` | `Maps.TransformedEntriesSortedMap`, `AbstractMapBasedMultimap.SortedAsMap` |
| 3 | добавлен `throws IOException` конструктору | `carnisjdk.java.net.NetMulticastSocket` (неявный `super()` у `MulticastSocket`) |

Причина правок — различия SDK teavm-javac и JDK 17 (`SequencedMap.reversed()`,
`FileSystemProvider.newFileSystem(Path, Map)`, `Closeable.close()` без `throws`), а не код мода.

## Два пробела SDK, закрытые при проверке

Исходники мода не менялись; правки сделаны в копии, которая подаётся компилятору.

1. **`java.util.UUID`** в SDK не реализует `Comparable` и не имеет `nameUUIDFromBytes(byte[])`
   и `getLeastSignificantBits()`. Класс заменён полной заглушкой JRE
   (`carnisjdk.java.util.UUID`, `--sdkstub java.util.UUID`).
2. **`Long.hashCode(long)`** в SDK отсутствует. В копии мода вызов переписан в
   `Long.valueOf(x).hashCode()` (`SporeAirData.java:75` и `:116`).

В JDK 17 оба API есть, поэтому в реальной сборке эти места проблем не создают.

## Чего эта проверка не даёт

- Не проверяется поведение в игре: момент срабатывания слоя охоты, затухание, громкость по
  расстоянию, сетевой обмен (`PROTOCOL_VERSION` 3 → 4), миксины и рефмапы, сборка ForgeGradle
  и обработка аннотаций.
- Тела методов зависимостей заменены на `throw new UnsupportedOperationException();` — проверка
  идёт по сигнатурам, а не по семантике.
- Компилятор teavm-javac печатает не больше 100 диагностик за запуск; итоговые прогоны дали 0.
