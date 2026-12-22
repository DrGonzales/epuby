-- epuby Bibliotheks-Schema (SQLite + FTS5 + JSON1)

CREATE TABLE IF NOT EXISTS books (
    id            INTEGER PRIMARY KEY,
    title         TEXT NOT NULL,
    sort_title    TEXT DEFAULT '',
    authors       TEXT NOT NULL DEFAULT '[]',   -- JSON-Liste
    author_sort   TEXT DEFAULT '',
    series        TEXT DEFAULT '',
    series_index  REAL,
    language      TEXT DEFAULT '',
    publisher     TEXT DEFAULT '[]',            -- JSON-Liste
    pubdate       TEXT DEFAULT '',
    identifiers   TEXT DEFAULT '[]',            -- JSON: [{"scheme","value"}]
    tags          TEXT DEFAULT '[]',            -- JSON-Liste
    description   TEXT DEFAULT '',
    rating        INTEGER DEFAULT 0,
    file_path     TEXT NOT NULL UNIQUE,         -- relativ zum Archiv-Ordner
    file_hash     TEXT,                         -- SHA-256
    file_size     INTEGER,
    file_mtime    REAL,
    cover_path    TEXT,                         -- relativ zum Daten-Ordner
    last_exported_at TEXT,                      -- letzter erfolgreicher Export (UTC)
    added_at      TEXT DEFAULT (datetime('now')),
    updated_at    TEXT
);

CREATE INDEX IF NOT EXISTS idx_books_hash ON books(file_hash);

-- Volltextindex, per Trigger synchron gehalten
CREATE VIRTUAL TABLE IF NOT EXISTS books_fts USING fts5(
    title, authors, series, publisher, description, tags,
    content='books', content_rowid='id'
);

CREATE TRIGGER IF NOT EXISTS books_ai AFTER INSERT ON books BEGIN
    INSERT INTO books_fts(rowid, title, authors, series, publisher, description, tags)
    VALUES (new.id, new.title, new.authors, new.series, new.publisher,
            new.description, new.tags);
END;

CREATE TRIGGER IF NOT EXISTS books_ad AFTER DELETE ON books BEGIN
    INSERT INTO books_fts(books_fts, rowid, title, authors, series, publisher, description, tags)
    VALUES ('delete', old.id, old.title, old.authors, old.series, old.publisher,
            old.description, old.tags);
END;

CREATE TRIGGER IF NOT EXISTS books_au AFTER UPDATE ON books BEGIN
    INSERT INTO books_fts(books_fts, rowid, title, authors, series, publisher, description, tags)
    VALUES ('delete', old.id, old.title, old.authors, old.series, old.publisher,
            old.description, old.tags);
    INSERT INTO books_fts(rowid, title, authors, series, publisher, description, tags)
    VALUES (new.id, new.title, new.authors, new.series, new.publisher,
            new.description, new.tags);
END;

CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT
);

-- Benannte Sammlungen (many-to-many zu Büchern, unabhängig von Tags/Serie)
CREATE TABLE IF NOT EXISTS collections (
    id         INTEGER PRIMARY KEY,
    name       TEXT NOT NULL UNIQUE COLLATE NOCASE,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS book_collections (
    book_id       INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    collection_id INTEGER NOT NULL REFERENCES collections(id) ON DELETE CASCADE,
    added_at      TEXT DEFAULT (datetime('now')),
    PRIMARY KEY (book_id, collection_id)
);

CREATE INDEX IF NOT EXISTS idx_book_collections_collection
    ON book_collections(collection_id);

-- Letzte Leseposition pro Buch (wird beim Löschen des Buchs mit entfernt)
CREATE TABLE IF NOT EXISTS reading_positions (
    book_id       INTEGER PRIMARY KEY REFERENCES books(id) ON DELETE CASCADE,
    chapter       INTEGER NOT NULL DEFAULT 0,
    scroll_offset REAL NOT NULL DEFAULT 0,   -- Altdaten, nicht mehr beschrieben
    page          INTEGER NOT NULL DEFAULT 0, -- aktuelle Seite im Kapitel
    updated_at    TEXT DEFAULT (datetime('now'))
);