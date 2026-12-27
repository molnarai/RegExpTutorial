-- PostgreSQL, MySQL, MariaDB and SQLite
DROP TABLE IF EXISTS log;
CREATE TABLE log (n integer PRIMARY KEY, line varchar(200) NOT NULL);
INSERT INTO log (n, line) VALUES
  (1, '2026-12-26 22:36:58 INFO user=carol id=1042'),
  (2, '2026-12-26 22:37:01 ERROR user=alice id=4711'),
  (3, '2026-12-26 22:37:05 WARN user=bob id=77 msg="disk 91% full"'),
  (4, '2026-12-27 00:02:13 ERROR user=bob id=4712 msg="timeout after 30s"'),
  (5, '2026-12-27 00:02:14 INFO user=dave id=1043 msg="no ERROR found"'),
  (6, '2026-13-45 99:99:99 ERROR user=mallory id=0');
