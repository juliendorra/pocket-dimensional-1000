CREATE TABLE observations (
  owner TEXT NOT NULL,
  id TEXT NOT NULL,
  captured INTEGER NOT NULL,
  metadata TEXT NOT NULL,
  PRIMARY KEY(owner,id)
);
--> statement-breakpoint
CREATE INDEX observation_time ON observations(owner, captured DESC);
