-- Step 5 (29 Nov 2026): planning-context events for PLAN.md section 16 (jr/context_features.py). Read-only.
-- MySQL writes the files to C:/Project/mysql_exports; copy them to data/raw/tawos_all/.
DROP TEMPORARY TABLE IF EXISTS study_projects;
CREATE TEMPORARY TABLE study_projects AS SELECT s.Project_ID FROM tawos.sprint s JOIN tawos.project p ON p.ID = s.Project_ID WHERE s.State = 'CLOSED' AND s.Start_Date IS NOT NULL AND s.End_Date IS NOT NULL AND s.Complete_Date IS NOT NULL AND s.End_Date >= s.Start_Date AND s.Complete_Date >= s.Start_Date AND TRIM(p.Name) NOT IN ('MongoDB Compass', 'The Mongo C++ driver', 'The Mongo Java driver') GROUP BY s.Project_ID HAVING COUNT(*) >= 30;
-- (a) fix version, planned end, rank and priority changes
SELECT c.Issue_ID, LOWER(c.Field), IFNULL(c.From_String, ''), IFNULL(c.To_String, ''), c.Creation_Date FROM tawos.change_log c JOIN tawos.issue i ON i.ID = c.Issue_ID WHERE i.Project_ID IN (SELECT Project_ID FROM study_projects) AND LOWER(c.Field) IN ('fix version', 'planned end', 'rank', 'priority') ORDER BY c.Issue_ID, c.Creation_Date, c.ID INTO OUTFILE 'C:/Project/mysql_exports/tawos_context_log.csv' FIELDS TERMINATED BY ',' ENCLOSED BY '"' LINES TERMINATED BY '\n';
-- (b) final fix versions (fallback for issues whose fix version never changed)
SELECT f.Issue_ID, COUNT(*) FROM tawos.fix_version f JOIN tawos.issue i ON i.ID = f.Issue_ID WHERE i.Project_ID IN (SELECT Project_ID FROM study_projects) GROUP BY f.Issue_ID INTO OUTFILE 'C:/Project/mysql_exports/tawos_fix_version_final.csv' FIELDS TERMINATED BY ',' ENCLOSED BY '"' LINES TERMINATED BY '\n';
-- (c) days with any activity (a change or a comment) per issue (MySQL cannot open a temporary table twice in one
--     query, so the comment branch uses a copy)
DROP TEMPORARY TABLE IF EXISTS study_projects2;
CREATE TEMPORARY TABLE study_projects2 AS SELECT Project_ID FROM study_projects;
SELECT x.Issue_ID, x.d FROM (SELECT c.Issue_ID, DATE(c.Creation_Date) AS d FROM tawos.change_log c JOIN tawos.issue i ON i.ID = c.Issue_ID WHERE i.Project_ID IN (SELECT Project_ID FROM study_projects) UNION SELECT m.Issue_ID, DATE(m.Creation_Date) FROM tawos.comment m JOIN tawos.issue i ON i.ID = m.Issue_ID WHERE i.Project_ID IN (SELECT Project_ID FROM study_projects2)) x INTO OUTFILE 'C:/Project/mysql_exports/tawos_activity_days.csv' FIELDS TERMINATED BY ',' ENCLOSED BY '"' LINES TERMINATED BY '\n';
