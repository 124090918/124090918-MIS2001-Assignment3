-- Runs automatically when the MySQL container is created for the first time.
CREATE DATABASE IF NOT EXISTS taskflow;
USE taskflow;

CREATE TABLE IF NOT EXISTS tasks (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    title       VARCHAR(200) NOT NULL,
    description VARCHAR(2000) NOT NULL DEFAULT '',
    status      VARCHAR(20) NOT NULL DEFAULT 'todo'
                CHECK (status IN ('todo', 'in_progress', 'done')),
    priority    VARCHAR(10) NOT NULL DEFAULT 'medium'
                CHECK (priority IN ('low', 'medium', 'high')),
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- Seed sample rows only on a fresh database volume.
INSERT INTO tasks (title, description, status, priority)
SELECT seed.title, seed.description, seed.status, seed.priority
FROM (
    SELECT 'Review MIS2001 assignment 3' AS title,
           'Read the assignment brief and plan the architecture.' AS description,
           'done' AS status, 'high' AS priority
    UNION ALL
    SELECT 'Build the REST API',
           'Implement task CRUD endpoints with Flask.',
           'in_progress', 'high'
    UNION ALL
    SELECT 'Containerize all components',
           'Write Dockerfiles and a Compose file for frontend, backend and DB.',
           'todo', 'medium'
    UNION ALL
    SELECT 'Set up GitHub Actions',
           'Add CI and CD workflow with tests and image builds.',
           'todo', 'medium'
) AS seed
WHERE NOT EXISTS (SELECT 1 FROM tasks);
