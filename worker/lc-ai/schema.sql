-- lemon-lc-ai (12-02): its own spend counter, one row per UTC month (micro-dollars, checks). Separate database from lemon-store on purpose.
CREATE TABLE IF NOT EXISTS spend (m TEXT PRIMARY KEY, micro INTEGER NOT NULL, n INTEGER NOT NULL);
