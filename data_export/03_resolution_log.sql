-- Step 3 (29 Nov 2026): resolution history of the study projects, for the reopened-issue audit
-- (jr/reopen_audit_tawos.py). Read-only. Move the output to data/raw/tawos_all/tawos_resolution_log.csv.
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
SELECT c.Issue_ID, c.Field, IFNULL(c.From_String, ''), IFNULL(c.To_String, ''), c.Creation_Date
FROM tawos.change_log c
JOIN tawos.issue i ON i.ID = c.Issue_ID
WHERE i.Project_ID IN (SELECT Project_ID FROM study_projects)
  AND LOWER(c.Field) = 'resolution'
ORDER BY c.Issue_ID, c.Creation_Date, c.ID
INTO OUTFILE 'C:/ProgramData/MySQL/MySQL Server 8.0/Uploads/tawos_resolution_log.csv'
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' ESCAPED BY ''
LINES TERMINATED BY '\n';
