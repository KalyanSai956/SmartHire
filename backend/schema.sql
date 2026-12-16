-- Review before applying with a database owner. No Data API access.
create schema if not exists smarthire;
revoke all on schema smarthire from public;
create table if not exists smarthire.runs (
 id uuid primary key, user_id uuid not null references auth.users(id) on delete cascade,
 created timestamptz not null default now(), data jsonb not null,
 complete boolean not null default false
);
create index if not exists run_owner on smarthire.runs(user_id,created desc);
-- Deliberately independent of history and auth deletion.
create table if not exists smarthire.usage (
 run uuid primary key, identity_key text not null, account_key text not null,
 month date not null, expires timestamptz
);
create index if not exists usage_month on smarthire.usage(month,identity_key);
create table if not exists smarthire.spend (
 day date primary key, reserved_usd numeric not null check(reserved_usd>=0)
);
alter table smarthire.runs enable row level security;
alter table smarthire.usage enable row level security;
alter table smarthire.spend enable row level security;
-- Connect as table owner from FastAPI only. Check existing public tables
-- before deployment, especially user references without ON DELETE CASCADE.
select table_name,column_name from information_schema.columns
 where table_schema='public' and column_name in ('user_id','owner_id');
-- Optional maintenance, run daily
-- delete from smarthire.runs where not complete and created < now()-interval '1 day';
-- delete from smarthire.usage where month < date_trunc('month',now() at time zone 'Asia/Kolkata');
