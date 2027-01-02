-- The civilization's own schema, in the database it serves: made whole
-- in a fresh database. This runs at every start, and each statement does
-- nothing where what it makes is there, so a civilization's own database
-- is left as it is. No other version's database is brought forward, or
-- asked about.

CREATE SCHEMA IF NOT EXISTS diverge;

-- Nothing that is not the civilization reads these tables: no role but the
-- civilization's has any business in this schema.
REVOKE ALL ON SCHEMA diverge FROM PUBLIC;

CREATE TABLE IF NOT EXISTS diverge.accounts (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    -- The identity the account is: the issuer and the subject of the
    -- token a client presents, one account per identity.
    issuer      TEXT NOT NULL,
    subject     TEXT NOT NULL,
    description TEXT,
    -- The wire's Authorizer, as JSON. Which tool it is, where it is
    -- one, is in `tools_named`.
    authorizer  JSONB NOT NULL,
    -- Sorted bytewise, deduplicated, rewritten whole.
    tags        TEXT[] NOT NULL DEFAULT '{}',
    -- When a client's first connection as it last began, or its last
    -- one ended.
    last_connected TIMESTAMPTZ,
    created     TIMESTAMPTZ NOT NULL DEFAULT now(),
    -- The wire's Creator, as JSON. Null for an account the civilization
    -- made itself, for an administrator its configuration names.
    creator     JSONB,
    -- Whether it is an administrator, whose authorizer is asked nothing:
    -- settled at every start, from the configuration.
    admin       BOOLEAN NOT NULL DEFAULT false,
    -- The last number of its log that was deleted: rule 2 of the logs.
    logs_index  INTEGER NOT NULL DEFAULT 0,
    UNIQUE (issuer, subject)
);

-- A template is held by the hash of its own JSON; a deleted one keeps
-- its row, so that one made anew is the one that was deleted, with the
-- first create's creator and time.
CREATE TABLE IF NOT EXISTS diverge.agents_templates (
    id       TEXT PRIMARY KEY,
    template JSONB NOT NULL,
    tags     TEXT[] NOT NULL DEFAULT '{}',
    created  TIMESTAMPTZ NOT NULL DEFAULT now(),
    creator  JSONB NOT NULL,
    deleted  BOOLEAN NOT NULL DEFAULT false
);

-- A tool template: made by a create. Its own delete removes it, which is
-- refused while a tool is made from it or an agent template lists it, and
-- so does the delete of an agent where the template names a tool of that
-- agent's its authorizer and is that agent's alone.
CREATE TABLE IF NOT EXISTS diverge.tools_templates (
    id       TEXT PRIMARY KEY,
    template JSONB NOT NULL,
    tags     TEXT[] NOT NULL DEFAULT '{}',
    created  TIMESTAMPTZ NOT NULL DEFAULT now(),
    creator  JSONB NOT NULL,
    deleted  BOOLEAN NOT NULL DEFAULT false
);

-- The tools an agent template lists, by their templates, `place` the
-- order it lists them in: what every agent of it has for as long as the
-- agent is. The rows are written with the template and removed with its
-- delete, so a tool template with a row here is one an agent template
-- that is not deleted lists, and is not deleted itself.
CREATE TABLE IF NOT EXISTS diverge.agents_templates_tools (
    agents_template TEXT NOT NULL REFERENCES diverge.agents_templates(id) ON DELETE CASCADE,
    tools_template  TEXT NOT NULL REFERENCES diverge.tools_templates(id) ON DELETE RESTRICT,
    place           BIGINT NOT NULL,
    PRIMARY KEY (agents_template, tools_template)
);
CREATE INDEX IF NOT EXISTS agents_templates_tools_template ON diverge.agents_templates_tools (tools_template);

-- The once-and-for-all index of a container among those made the same
-- way: one row per way, advanced in the transaction that makes the
-- container, so a crash mid-create never hands one number to two.
CREATE TABLE IF NOT EXISTS diverge.counters (
    key         TEXT PRIMARY KEY,
    next        BIGINT NOT NULL
);

-- A compartment of the database a container reaches: one login role
-- and one database of the same name, which `role` is. On record from
-- the moment what it is of is made — an agent or a tool — whether or
-- not its role has been made yet, which the first
-- connection that names it does. `compartment` is it whole, as the
-- wire names it, an agent in it by its template and index; `kind` is
-- what kind of container it is of: `agent` or `tool`.
CREATE TABLE IF NOT EXISTS diverge.postgres_compartments (
    role        TEXT PRIMARY KEY,
    compartment JSONB NOT NULL,
    kind        TEXT NOT NULL,
    tags        TEXT[] NOT NULL DEFAULT '{}',
    created     TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- A compartment taken off record whose database and role are still
-- to be dropped: put here in the transaction that takes it off
-- record, since a database cannot be dropped inside one, and taken
-- out once both are gone. What a crash left here is dropped at the
-- next start.
CREATE TABLE IF NOT EXISTS diverge.postgres_compartments_dropping (
    role        TEXT PRIMARY KEY
);

-- A compartment whose database was made whole: made, its `PUBLIC`
-- given nothing on it, and opened. A database that
-- is there with no row here was cut short by a crash, and its making
-- is finished; one with a row is the owner's, as the owner has left
-- it. Taken out with the compartment's drop.
CREATE TABLE IF NOT EXISTS diverge.postgres_compartments_made (
    role        TEXT PRIMARY KEY
);

-- An agent: a template, and the name its create gave it, if it gave
-- one. No account: an agent holds none. The container is
-- work made from the row, never the row.
CREATE TABLE IF NOT EXISTS diverge.agents (
    id                    BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    template              TEXT NOT NULL,
    index                 BIGINT NOT NULL,
    name                  TEXT UNIQUE,
    -- The provider it was last deployed on.
    last_provider         JSONB,
    -- When its container last came up or went down.
    last_deployed         TIMESTAMPTZ,
    -- When it last began or ceased working: an agent's loop, a tool's
    -- calls and reads in flight.
    last_active           TIMESTAMPTZ,
    tags                  TEXT[] NOT NULL DEFAULT '{}',
    created               TIMESTAMPTZ NOT NULL DEFAULT now(),
    creator               JSONB NOT NULL,
    -- The last number of its log that was deleted: rule 2 of the logs.
    logs_index            INTEGER NOT NULL DEFAULT 0,
    -- The number of the last `inactive` or `undeployed` of its log that
    -- was deleted: how a watch that had not read it knows it is gone.
    logs_ended            INTEGER NOT NULL DEFAULT 0,
    -- The highest id of a structured decision, or of answers to one,
    -- deleted from its log, where any was: no id is given twice.
    logs_decision         BIGINT,
    UNIQUE (template, index)
);

-- The providers the civilization works with: one record per provider
-- identity, with the direction its connection is made in — the
-- provider's dialling in from the addresses it may, or the address the
-- civilization dials — and whether it is enabled.
CREATE TABLE IF NOT EXISTS diverge.providers (
    issuer      TEXT NOT NULL,
    subject     TEXT NOT NULL,
    direction   JSONB NOT NULL,
    enabled     BOOLEAN NOT NULL DEFAULT TRUE,
    description TEXT NOT NULL DEFAULT '',
    tags        TEXT[] NOT NULL DEFAULT '{}',
    created     TIMESTAMPTZ NOT NULL,
    creator     JSONB NOT NULL,
    PRIMARY KEY (issuer, subject),
    CONSTRAINT providers_direction CHECK (direction->>'direction' IN ('incoming', 'outgoing'))
);

-- The remote civilizations this civilization reaches: one record per account of
-- ours on one of them. Several records may name the same remote. Keyed
-- by the ID, the hash of the remote and our identity — the u64
-- bit-cast to a BIGINT — so neither of those is ever changed.
CREATE TABLE IF NOT EXISTS diverge.civilizations (
    id               BIGINT PRIMARY KEY,
    description      TEXT NOT NULL DEFAULT '',
    civilization_issuer    TEXT NOT NULL,
    civilization_subject   TEXT NOT NULL,
    identity_issuer  TEXT NOT NULL,
    identity_subject TEXT NOT NULL,
    -- Where the remote is dialled: a `host:port`, or a URL. No part
    -- of the ID, and changed by an edit.
    address          TEXT NOT NULL,
    tags             TEXT[] NOT NULL DEFAULT '{}',
    created          TIMESTAMPTZ NOT NULL,
    creator          JSONB NOT NULL
);

-- A tool: a tool template under one owner. The container is work
-- made from the row, never the row. `scope` says whose it is:
--
-- - `instance`: one agent's, `owner_agent`, as its template's image's
--   scope says; one per template and agent, gone with the agent.
-- - `template`: nobody's in particular, as the image's scope says; one
--   per template, lazy or eager alike.
--
-- One is made by the first agent that has the tool — see `tools_holds` —
-- or the first naming of it as an authorizer, and stays, whether anything has the tool or
-- not, until the tool or the agent that owns it is deleted.
CREATE TABLE IF NOT EXISTS diverge.tools (
    id             BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    template       TEXT NOT NULL,
    -- `instance` or `template`.
    scope          TEXT NOT NULL,
    owner_agent    BIGINT REFERENCES diverge.agents(id) ON DELETE CASCADE,
    tags           TEXT[] NOT NULL DEFAULT '{}',
    -- When its container last came up or went down.
    last_deployed  TIMESTAMPTZ,
    -- When its calls and reads in flight last began or ceased.
    last_active    TIMESTAMPTZ,
    created        TIMESTAMPTZ NOT NULL DEFAULT now(),
    creator        JSONB NOT NULL,
    -- The last number of its log that was deleted: rule 2 of the logs.
    logs_index     INTEGER NOT NULL DEFAULT 0,
    CONSTRAINT tools_scope CHECK (
        (scope = 'instance' AND owner_agent IS NOT NULL)
        OR (scope = 'template' AND owner_agent IS NULL)
    )
);
CREATE UNIQUE INDEX IF NOT EXISTS tools_per_agent
    ON diverge.tools (template, owner_agent) WHERE scope = 'instance';
CREATE UNIQUE INDEX IF NOT EXISTS tools_per_template
    ON diverge.tools (template) WHERE scope = 'template';
CREATE INDEX IF NOT EXISTS tools_template ON diverge.tools (template);
CREATE INDEX IF NOT EXISTS tools_owner_agent ON diverge.tools (owner_agent);

-- The paths of what the tools expose: each one tool's, and no other's,
-- from the tool's making, which writes them, until its delete, whether
-- anything has the tool or not. `place` is the order the tool's template
-- lists them in.
CREATE TABLE IF NOT EXISTS diverge.exposures (
    path  TEXT PRIMARY KEY,
    tool  BIGINT NOT NULL REFERENCES diverge.tools(id) ON DELETE CASCADE,
    -- `frontend` or `api`.
    door  TEXT NOT NULL,
    place BIGINT NOT NULL
);
CREATE INDEX IF NOT EXISTS exposures_tool ON diverge.exposures (tool);

-- An agent that has a tool: by its template, which lists the tool's —
-- see `agents_templates_tools` — or attached to it. Those of its template
-- are written with the agent, and removed only with it; one attached is
-- written by the attach and removed by a detach. `seq` is the order the
-- agent came to have the tool, which is the order it is served its tools
-- in: its template's first, as the template lists them.
CREATE TABLE IF NOT EXISTS diverge.tools_holds (
    tool        BIGINT NOT NULL REFERENCES diverge.tools(id) ON DELETE CASCADE,
    agent       BIGINT NOT NULL REFERENCES diverge.agents(id) ON DELETE CASCADE,
    seq         BIGINT GENERATED ALWAYS AS IDENTITY,
    PRIMARY KEY (tool, agent)
);
CREATE INDEX IF NOT EXISTS tools_holds_agent ON diverge.tools_holds (agent);

-- An account, an agent template or a tool template that names a tool its
-- authorizer: one row for each that names one, and none for one whose
-- authorizer is `admin` or `none`. A tool named is not deleted, nor is the agent
-- that owns it, which the row's reference holds the database to as well.
-- `seq` is the order they came to name them in.
CREATE TABLE IF NOT EXISTS diverge.tools_named (
    seq             BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tool            BIGINT NOT NULL REFERENCES diverge.tools(id) ON DELETE RESTRICT,
    account         BIGINT UNIQUE REFERENCES diverge.accounts(id) ON DELETE CASCADE,
    agents_template TEXT UNIQUE REFERENCES diverge.agents_templates(id) ON DELETE CASCADE,
    tools_template  TEXT UNIQUE REFERENCES diverge.tools_templates(id) ON DELETE CASCADE,
    CONSTRAINT tools_named_namer CHECK (num_nonnulls(account, agents_template, tools_template) = 1)
);
CREATE INDEX IF NOT EXISTS tools_named_tool ON diverge.tools_named (tool);

-- The identities the civilization is signed in with, one row each, whole:
-- how it refreshes, its tokens, and the 32-byte seed of the ML-DSA-87 key
-- they are bound to. Both times are seconds since the Unix epoch.
-- THIS TABLE HOLDS SECRETS. Nothing but the civilization reads it: whatever
-- is ever given to read this schema is not given this table.
CREATE TABLE IF NOT EXISTS diverge.identities (
    issuer         TEXT NOT NULL,
    subject        TEXT NOT NULL,
    client_id      TEXT NOT NULL,
    token_endpoint TEXT NOT NULL,
    scope          TEXT NOT NULL,
    resource       TEXT,
    refresh_token  TEXT NOT NULL,
    access_token   TEXT NOT NULL,
    access_expires BIGINT NOT NULL,
    id_token       TEXT,
    id_expires     BIGINT,
    key            BYTEA NOT NULL,
    PRIMARY KEY (issuer, subject)
);

-- The tags on the civilization's identities, one row per tagged identity,
-- by its issuer and its subject: apart from diverge.identities, since an
-- identity that is a file of the root's is tagged too. A row whose identity
-- is in neither place is one that is missing, and is listed so; deleting an
-- identity deletes its row here with it.
CREATE TABLE IF NOT EXISTS diverge.identity_tags (
    issuer      TEXT NOT NULL,
    subject     TEXT NOT NULL,
    tags        TEXT[] NOT NULL DEFAULT '{}',
    PRIMARY KEY (issuer, subject)
);

-- What the civilization has learnt of an image's /.diverge/DIVERGE.md, by digest: a
-- digest is the image, so an answer found once is the answer for good.
-- `document` is the document parsed. Only a document is recorded: an
-- image that ships none, or one that does not parse, has no row.
CREATE TABLE IF NOT EXISTS diverge.image_info (
    digest   TEXT PRIMARY KEY,
    document JSONB NOT NULL
);

-- The icons the civilization has read of an image, by digest and by which of
-- the three: `icon` is 'svg', '512' or '64', for the image's icon.svg,
-- icon-512.png or icon-64.png, and `bytes` the file, at most 1048576
-- bytes and a valid image of its kind. Only an icon is recorded: an image that ships none, one too
-- large, and a failure have no row.
CREATE TABLE IF NOT EXISTS diverge.image_icons (
    digest TEXT NOT NULL,
    icon   TEXT NOT NULL,
    bytes  BYTEA NOT NULL,
    PRIMARY KEY (digest, icon)
);

-- The graph of who sent to whom through the civilization: one row per
-- sender and receiver, with a count raised at every occurrence since
-- the first, and never timed: the id orders the edges by when each
-- was added. Each end is its kind and the columns that kind uses: an
-- account by its identity, compared by value, its edges deleted by
-- the account's delete; an
-- agent or a tool by its row, so its
-- delete — or the delete of what it went with — takes its edges.
CREATE TABLE IF NOT EXISTS diverge.events (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    -- `account`, `agent` or `tool`.
    sender_kind         TEXT NOT NULL,
    sender_issuer       TEXT,
    sender_subject      TEXT,
    sender_agent        BIGINT REFERENCES diverge.agents(id) ON DELETE CASCADE,
    sender_tool         BIGINT REFERENCES diverge.tools(id) ON DELETE CASCADE,
    -- `account`, `agent` or `tool`.
    receiver_kind       TEXT NOT NULL,
    receiver_issuer     TEXT,
    receiver_subject    TEXT,
    receiver_agent      BIGINT REFERENCES diverge.agents(id) ON DELETE CASCADE,
    receiver_tool       BIGINT REFERENCES diverge.tools(id) ON DELETE CASCADE,
    count               BIGINT NOT NULL DEFAULT 1,
    CONSTRAINT events_sender CHECK (
        (sender_kind = 'account' AND sender_issuer IS NOT NULL AND sender_subject IS NOT NULL
            AND sender_agent IS NULL AND sender_tool IS NULL)
        OR (sender_kind = 'agent' AND sender_agent IS NOT NULL AND sender_issuer IS NULL
            AND sender_subject IS NULL AND sender_tool IS NULL)
        OR (sender_kind = 'tool' AND sender_tool IS NOT NULL AND sender_issuer IS NULL
            AND sender_subject IS NULL AND sender_agent IS NULL)
    ),
    CONSTRAINT events_receiver CHECK (
        (receiver_kind = 'account' AND receiver_issuer IS NOT NULL AND receiver_subject IS NOT NULL
            AND receiver_agent IS NULL AND receiver_tool IS NULL)
        OR (receiver_kind = 'agent' AND receiver_agent IS NOT NULL AND receiver_issuer IS NULL
            AND receiver_subject IS NULL AND receiver_tool IS NULL)
        OR (receiver_kind = 'tool' AND receiver_tool IS NOT NULL AND receiver_issuer IS NULL
            AND receiver_subject IS NULL AND receiver_agent IS NULL)
    ),
    CONSTRAINT events_edge UNIQUE NULLS NOT DISTINCT (sender_kind, sender_issuer, sender_subject, sender_agent, sender_tool,
        receiver_kind, receiver_issuer, receiver_subject, receiver_agent, receiver_tool)
);
CREATE INDEX IF NOT EXISTS events_sender_agent ON diverge.events (sender_agent);
CREATE INDEX IF NOT EXISTS events_receiver_agent ON diverge.events (receiver_agent);
CREATE INDEX IF NOT EXISTS events_sender_tool ON diverge.events (sender_tool);
CREATE INDEX IF NOT EXISTS events_receiver_tool ON diverge.events (receiver_tool);

-- The requests pending: a question one party put to others that no
-- answer has ended. A row lives exactly as long as its creator's
-- `requests create` scope: the scope inserts it, and the first answer
-- taken or the scope's end deletes it; the civilization deletes every row at
-- its start, since no scope outlives the civilization that served it. Whom
-- it addresses is `addressed`, the create's `to` as JSON; a row whose creator's scope is gone is listed to nobody.
CREATE TABLE IF NOT EXISTS diverge.requests (
    -- Drawn at random by the civilization: a uuid.
    id          TEXT PRIMARY KEY,
    request     JSONB NOT NULL,
    respondable BOOLEAN NOT NULL,
    addressed   JSONB NOT NULL,
    creator     JSONB NOT NULL,
    created     TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- The logs: every agent's, every tool's, and every account's command
-- log, one row per entry. The rules:
--
-- 1. **Whose** log an entry is in is `owner`, the row's id, in the table
--    `owner_type` says: `agents`, `tools` or `accounts`.
-- 2. **`index`** is the entry's `logs_index`: from 1 in each log, and
--    never given again. What a request deletes of a log is always the
--    oldest of it, and the last number so deleted is kept on the owner's
--    own row, as its `logs_index`, in the same transaction; so a log's
--    last number is the greater of its latest entry's and that one.
--    Appends to one log are made one at a time, under its live lock,
--    each numbered one past it. An append made again, since it seemed
--    to fail, is given the same number, so it is kept once.
-- 3. **`type` and `item`** are the entry's item: its type, and its other
--    members as JSON. `item` never carries `type` itself, nor the
--    entry's `logs_index` and `created`, which are columns.
--    It is JSON and not JSONB: the text as it was written, which takes
--    no more room than it had. A JSONB of the same value may take
--    several times as much, and past 255 MiB is refused.
-- 4. **No U+0000 in `item`**, which no operator of the database reads:
--    each one an item carries is kept as U+FFFD.
-- 5. **`answers`, `joins` and `latest` are read from `item`**, for a log
--    to be told about without its items, which may be 64 MiB each.
--    `answers` is the `index` of the call or the read that a tool's
--    entry finishes, whose result, error or interruption it is. `joins`
--    is what an agent's entry is one with others by: a tool call's and
--    its response's id, hashed; a structured decision's and its answers'
--    id, in digits; a user part's sender, hashed. `latest` is
--    when an error was last counted, written with its `count`. Each is
--    null in every other entry.
-- 6. **No foreign key.** `owner` names a row of one of three tables. A
--    log goes once its owner has, nothing is kept for an owner that is
--    gone, and what a crash leaves is deleted at the next start.
-- 7. **One index of every entry**, the primary key: each more is work at
--    every append. One more holds only where an agent's stretches of work
--    end, which a delete looks for however long the log is.
--
-- The types read as their names in a query, and take four bytes. Every
-- item type of the wire's three logs is one of `log_type`.
DO $types$
BEGIN
    IF to_regtype('diverge.log_owner_type') IS NULL THEN
        CREATE TYPE diverge.log_owner_type AS ENUM ('agent', 'tool', 'account');
    END IF;
    IF to_regtype('diverge.log_type') IS NULL THEN
        CREATE TYPE diverge.log_type AS ENUM (
            -- A run's life.
            'deployed', 'active', 'inactive', 'undeployed',
            -- What an agent was told, and what it said and did.
            'user_text_content', 'user_image_content', 'user_audio_content', 'user_resource', 'user_resource_link',
            'user_structured_decisions', 'structured_decisions_response',
            'assistant_reasoning', 'assistant_text_content', 'assistant_image_content', 'assistant_audio_content',
            'assistant_tool_call', 'assistant_refusal', 'tool_response',
            -- What was asked of a tool, and what it answered.
            'call', 'call_result', 'call_error', 'call_interrupted',
            'read', 'read_result', 'read_error', 'read_interrupted',
            -- What more than one kind of log holds.
            'notification', 'error', 'command'
        );
    END IF;
END
$types$;
CREATE TABLE IF NOT EXISTS diverge.logs (
    index      INTEGER NOT NULL,
    created    TIMESTAMPTZ NOT NULL,
    owner      BIGINT NOT NULL,
    owner_type diverge.log_owner_type NOT NULL,
    type       diverge.log_type NOT NULL,
    item       JSON NOT NULL,
    answers    INTEGER,
    joins      TEXT,
    latest     TIMESTAMPTZ,
    PRIMARY KEY (owner, owner_type, index)
);
CREATE INDEX IF NOT EXISTS logs_ends ON diverge.logs (owner, index) WHERE owner_type = 'agent' AND type IN ('inactive', 'undeployed');
