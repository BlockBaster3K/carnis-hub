package com.carnis.mod.client.gui;

import java.util.List;

/** Field notes use translation keys; each entry is paginated by the active game font. */
public final class CodexContent {
    public record Page(String title, String body, String note) { }
    public record Chapter(String title, List<Page> pages) { }

    public static final List<Chapter> CHAPTERS = List.of(
        new Chapter("codex.carnis.tab.0", List.of(
            new Page("codex.carnis.entry.0.title", "codex.carnis.entry.0.body", "codex.carnis.entry.0.note"),
            new Page("codex.carnis.entry.1.title", "codex.carnis.entry.1.body", "codex.carnis.entry.1.note"),
            new Page("codex.carnis.entry.2.title", "codex.carnis.entry.2.body", "codex.carnis.entry.2.note"),
            new Page("codex.carnis.entry.3.title", "codex.carnis.entry.3.body", "codex.carnis.entry.3.note"),
            new Page("codex.carnis.entry.4.title", "codex.carnis.entry.4.body", "codex.carnis.entry.4.note"),
            new Page("codex.carnis.entry.5.title", "codex.carnis.entry.5.body", "codex.carnis.entry.5.note"),
            new Page("codex.carnis.entry.20.title", "codex.carnis.entry.20.body", "codex.carnis.entry.20.note"),
            new Page("codex.carnis.entry.21.title", "codex.carnis.entry.21.body", "codex.carnis.entry.21.note"),
            new Page("codex.carnis.entry.22.title", "codex.carnis.entry.22.body", "codex.carnis.entry.22.note"),
            new Page("codex.carnis.entry.23.title", "codex.carnis.entry.23.body", "codex.carnis.entry.23.note"),
            new Page("codex.carnis.entry.31.title", "codex.carnis.entry.31.body", "codex.carnis.entry.31.note"),
            new Page("codex.carnis.entry.33.title", "codex.carnis.entry.33.body", "codex.carnis.entry.33.note"),
            new Page("codex.carnis.entry.36.title", "codex.carnis.entry.36.body", "codex.carnis.entry.36.note"),
            new Page("codex.carnis.entry.37.title", "codex.carnis.entry.37.body", "codex.carnis.entry.37.note"),
            new Page("codex.carnis.entry.38.title", "codex.carnis.entry.38.body", "codex.carnis.entry.38.note"),
            new Page("codex.carnis.entry.39.title", "codex.carnis.entry.39.body", "codex.carnis.entry.39.note"),
            new Page("codex.carnis.entry.54.title", "codex.carnis.entry.54.body", "codex.carnis.entry.54.note"))),
        new Chapter("codex.carnis.tab.1", List.of(
            new Page("codex.carnis.entry.6.title", "codex.carnis.entry.6.body", "codex.carnis.entry.6.note"),
            new Page("codex.carnis.entry.7.title", "codex.carnis.entry.7.body", "codex.carnis.entry.7.note"),
            new Page("codex.carnis.entry.8.title", "codex.carnis.entry.8.body", "codex.carnis.entry.8.note"),
            new Page("codex.carnis.entry.9.title", "codex.carnis.entry.9.body", "codex.carnis.entry.9.note"),
            new Page("codex.carnis.entry.10.title", "codex.carnis.entry.10.body", "codex.carnis.entry.10.note"),
            new Page("codex.carnis.entry.24.title", "codex.carnis.entry.24.body", "codex.carnis.entry.24.note"),
            new Page("codex.carnis.entry.25.title", "codex.carnis.entry.25.body", "codex.carnis.entry.25.note"),
            new Page("codex.carnis.entry.26.title", "codex.carnis.entry.26.body", "codex.carnis.entry.26.note"),
            new Page("codex.carnis.entry.27.title", "codex.carnis.entry.27.body", "codex.carnis.entry.27.note"),
            new Page("codex.carnis.entry.28.title", "codex.carnis.entry.28.body", "codex.carnis.entry.28.note"),
            new Page("codex.carnis.entry.32.title", "codex.carnis.entry.32.body", "codex.carnis.entry.32.note"),
            new Page("codex.carnis.entry.34.title", "codex.carnis.entry.34.body", "codex.carnis.entry.34.note"))),
        new Chapter("codex.carnis.tab.2", List.of(
            new Page("codex.carnis.entry.11.title", "codex.carnis.entry.11.body", "codex.carnis.entry.11.note"),
            new Page("codex.carnis.entry.12.title", "codex.carnis.entry.12.body", "codex.carnis.entry.12.note"),
            new Page("codex.carnis.entry.13.title", "codex.carnis.entry.13.body", "codex.carnis.entry.13.note"),
            new Page("codex.carnis.entry.14.title", "codex.carnis.entry.14.body", "codex.carnis.entry.14.note"),
            new Page("codex.carnis.entry.29.title", "codex.carnis.entry.29.body", "codex.carnis.entry.29.note"),
            new Page("codex.carnis.entry.35.title", "codex.carnis.entry.35.body", "codex.carnis.entry.35.note"))),
        new Chapter("codex.carnis.tab.3", List.of(
            new Page("codex.carnis.entry.15.title", "codex.carnis.entry.15.body", "codex.carnis.entry.15.note"),
            new Page("codex.carnis.entry.16.title", "codex.carnis.entry.16.body", "codex.carnis.entry.16.note"),
            new Page("codex.carnis.entry.17.title", "codex.carnis.entry.17.body", "codex.carnis.entry.17.note"),
            new Page("codex.carnis.entry.18.title", "codex.carnis.entry.18.body", "codex.carnis.entry.18.note"),
            new Page("codex.carnis.entry.19.title", "codex.carnis.entry.19.body", "codex.carnis.entry.19.note"),
            new Page("codex.carnis.entry.30.title", "codex.carnis.entry.30.body", "codex.carnis.entry.30.note"),
            new Page("codex.carnis.entry.47.title", "codex.carnis.entry.47.body", "codex.carnis.entry.47.note"),
            new Page("codex.carnis.entry.48.title", "codex.carnis.entry.48.body", "codex.carnis.entry.48.note"),
            new Page("codex.carnis.entry.49.title", "codex.carnis.entry.49.body", "codex.carnis.entry.49.note"),
            new Page("codex.carnis.entry.50.title", "codex.carnis.entry.50.body", "codex.carnis.entry.50.note"),
            new Page("codex.carnis.entry.51.title", "codex.carnis.entry.51.body", "codex.carnis.entry.51.note"),
            new Page("codex.carnis.entry.52.title", "codex.carnis.entry.52.body", "codex.carnis.entry.52.note"),
            new Page("codex.carnis.entry.53.title", "codex.carnis.entry.53.body", "codex.carnis.entry.53.note"),
            new Page("codex.carnis.entry.55.title", "codex.carnis.entry.55.body", "codex.carnis.entry.55.note"))),
        new Chapter("codex.carnis.tab.4", List.of(
            new Page("codex.carnis.entry.40.title", "codex.carnis.entry.40.body", "codex.carnis.entry.40.note"),
            new Page("codex.carnis.entry.41.title", "codex.carnis.entry.41.body", "codex.carnis.entry.41.note"),
            new Page("codex.carnis.entry.42.title", "codex.carnis.entry.42.body", "codex.carnis.entry.42.note"),
            new Page("codex.carnis.entry.43.title", "codex.carnis.entry.43.body", "codex.carnis.entry.43.note"),
            new Page("codex.carnis.entry.44.title", "codex.carnis.entry.44.body", "codex.carnis.entry.44.note"),
            new Page("codex.carnis.entry.45.title", "codex.carnis.entry.45.body", "codex.carnis.entry.45.note"),
            new Page("codex.carnis.entry.46.title", "codex.carnis.entry.46.body", "codex.carnis.entry.46.note")))
    );
    private CodexContent() { }
}
