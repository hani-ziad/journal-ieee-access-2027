-- Step 4 (29 Nov 2026): who owned and who touched each issue, and when, for the people features
-- (paper/PLAN_PEOPLE.md, jr/people_features.py). Read-only. Run in MySQL Workbench; MySQL writes the three
-- files to C:/Project/mysql_exports (secure_file_priv). Copy them to data/raw/tawos_all/.
DROP TEMPORARY TABLE IF EXISTS study_projects;
CREATE TEMPORARY TABLE study_projects AS
SELECT s.Project_ID
FROM tawos.sprint s
JOIN tawos.project p ON p.ID = s.Project_ID
WHERE s.State = 'CLOSED'
  AND s.Start_Date IS NOT NULL AND s.End_Date IS NOT NULL
  AND s.Complete_Date IS NOT NULL AND s.End_Date >= s.Start_Date
  AND s.Complete_Date >= s.Start_Date
  AND TRIM(p.Name) NOT IN ('MongoDB Compass', 'The Mongo C++ driver', 'The Mongo Java driver')
GROUP BY s.Project_ID
HAVING COUNT(*) >= 30;
-- (a) every assignee change: issue, from, to, time
SELECT c.Issue_ID, IFNULL(c.From_Value, ''), IFNULL(c.To_Value, ''), IFNULL(c.From_String, ''), IFNULL(c.To_String, ''), c.Creation_Date
FROM tawos.change_log c JOIN tawos.issue i ON i.ID = c.Issue_ID
WHERE i.Project_ID IN (SELECT Project_ID FROM study_projects) AND LOWER(c.Field) = 'assignee'
ORDER BY c.Issue_ID, c.Creation_Date, c.ID
INTO OUTFILE 'C:/Project/mysql_exports/tawos_assignee_log.csv'
FIELDS TERMINATED BY ',' ENCLOSED BY '"' LINES TERMINATED BY '\n';
-- (b) the first time each person changed each issue (any field)
SELECT c.Issue_ID, c.Author_ID, MIN(c.Creation_Date)
FROM tawos.change_log c JOIN tawos.issue i ON i.ID = c.Issue_ID
WHERE i.Project_ID IN (SELECT Project_ID FROM study_projects) AND c.Author_ID IS NOT NULL
GROUP BY c.Issue_ID, c.Author_ID
INTO OUTFILE 'C:/Project/mysql_exports/tawos_change_authors.csv'
FIELDS TERMINATED BY ',' ENCLOSED BY '"' LINES TERMINATED BY '\n';
-- (c) the first time each person commented on each issue
SELECT m.Issue_ID, m.Author_ID, MIN(m.Creation_Date)
FROM tawos.comment m JOIN tawos.issue i ON i.ID = m.Issue_ID
WHERE i.Project_ID IN (SELECT Project_ID FROM study_projects) AND m.Author_ID IS NOT NULL
GROUP BY m.Issue_ID, m.Author_ID
INTO OUTFILE 'C:/Project/mysql_exports/tawos_comment_authors.csv'
FIELDS TERMINATED BY ',' ENCLOSED BY '"' LINES TERMINATED BY '\n';
