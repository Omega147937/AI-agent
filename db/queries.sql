-- 业务查询（R3.2 / A4.2）：按班人数、请假到期、晚归名单
-- 惰性求值：只查询，不改数据。

-- 1) 按班人数（平均分不含缺考）
SELECT class_name AS 班级,
       COUNT(*) AS 人数,
       ROUND(AVG(score), 2) AS 平均分,
       SUM(CASE WHEN score IS NULL THEN 1 ELSE 0 END) AS 缺考
FROM students
GROUP BY class_name
ORDER BY class_name;

-- 2) 请假到期（未来 7 天内）
SELECT s.student_id AS 学号, s.name AS 姓名, s.class_name AS 班级,
       l.end_date AS 结束日期, l.reason AS 事由
FROM leaves l JOIN students s ON l.student_id = s.student_id
WHERE l.end_date BETWEEN date('now') AND date('now', '+7 days')
ORDER BY l.end_date;

-- 3) 晚归名单
SELECT student_id AS 学号, name AS 姓名, class_name AS 班级, late_return AS 晚归次数
FROM students
WHERE late_return > 0
ORDER BY late_return DESC;

-- 事务导入模板（A4.2）：异常整批回滚
-- BEGIN;
-- INSERT INTO students(student_id,name,college,class_name,score,late_return) VALUES (...);
-- -- 若任一行失败：ROLLBACK; 否则 COMMIT;
