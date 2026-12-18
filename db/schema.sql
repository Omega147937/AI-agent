-- Omega v1 数据库 schema（R3.2）
-- 四表：students / leaves / notices / kb_meta。学号唯一、日期 ISO、外键约束。
-- 空库一次建成功；重复执行不报错（IF NOT EXISTS）。

CREATE TABLE IF NOT EXISTS students (
  student_id   TEXT PRIMARY KEY,        -- 学号（唯一）
  name         TEXT NOT NULL,
  college      TEXT NOT NULL,
  class_name   TEXT NOT NULL,
  score        REAL,                    -- NULL = 缺考
  late_return  INTEGER NOT NULL DEFAULT 0,
  updated_at   TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_students_class ON students(class_name);
CREATE INDEX IF NOT EXISTS idx_students_college ON students(college);

CREATE TABLE IF NOT EXISTS leaves (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  student_id  TEXT NOT NULL REFERENCES students(student_id),
  start_date  TEXT NOT NULL,            -- ISO YYYY-MM-DD
  end_date    TEXT NOT NULL,
  reason      TEXT,
  status      TEXT NOT NULL DEFAULT 'pending',
  created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_leaves_student ON leaves(student_id);
CREATE INDEX IF NOT EXISTS idx_leaves_dates ON leaves(start_date, end_date);

CREATE TABLE IF NOT EXISTS notices (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  student_id  TEXT NOT NULL REFERENCES students(student_id),
  notice_type TEXT NOT NULL,
  notice_date TEXT NOT NULL,
  content     TEXT,
  created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_notices_student ON notices(student_id);

CREATE TABLE IF NOT EXISTS kb_meta (
  doc_id      TEXT PRIMARY KEY,
  title       TEXT NOT NULL,
  dept        TEXT,
  source      TEXT,
  doc_date    TEXT,
  chunk_count INTEGER NOT NULL DEFAULT 0,
  created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

-- 迁移记录
CREATE TABLE IF NOT EXISTS schema_migrations (
  version    TEXT PRIMARY KEY,
  applied_at TEXT NOT NULL DEFAULT (datetime('now')),
  note       TEXT
);
INSERT OR IGNORE INTO schema_migrations(version, note) VALUES ('v1', 'initial four tables');
