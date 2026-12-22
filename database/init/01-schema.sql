-- TaskFlow schema: runs once, when the database volume is empty.
CREATE TABLE IF NOT EXISTS tasks (
    id      SERIAL PRIMARY KEY,
    title   VARCHAR(160) NOT NULL,
    status  VARCHAR(20)  NOT NULL DEFAULT 'Pending'
            CHECK (status IN ('Pending', 'In Progress', 'Completed'))
);

-- One sample row so you can see the database is connected on first start
INSERT INTO tasks (title, status) VALUES ('Welcome to TaskFlow - data loaded from PostgreSQL', 'Completed');
