-- Migration: incremental sync support
-- Run this once against the Supabase Postgres database.

-- 1. transactions: picture_id is the only field that's always a unique, real
--    value (voucher rows share transaction_id = "-"), so it becomes the
--    natural dedupe key for upserts.
alter table transactions
  add column if not exists updated_at timestamptz not null default now();

alter table transactions
  add column if not exists raw_payload jsonb;

-- Unique constraint to upsert on. Safe to add even if transaction_id was the
-- previous primary key; both can coexist.
alter table transactions
  add constraint transactions_picture_id_unique unique (picture_id);

-- Real transaction_ids should still be deduped; "-" (voucher placeholder)
-- must not collide with itself.
create unique index if not exists transactions_transaction_id_unique
  on transactions (transaction_id)
  where transaction_id <> '-';

create index if not exists idx_transactions_settlement_date
  on transactions (settlement_date);

create index if not exists idx_transactions_transaction_time
  on transactions (transaction_time);

create index if not exists idx_transactions_kiosk_name
  on transactions (kiosk_name);

create index if not exists idx_transactions_status
  on transactions (status);

-- 2. sync_state: singleton watermark row.
create table if not exists sync_state (
  id          smallint primary key default 1 check (id = 1),
  watermark   timestamptz not null,
  locked_at   timestamptz,
  updated_at  timestamptz not null default now()
);

insert into sync_state (id, watermark)
values (1, '2026-01-01T00:00:00Z')
on conflict (id) do nothing;

-- 3. sync_runs: audit log, one row per sync execution.
create table if not exists sync_runs (
  run_id         bigint generated always as identity primary key,
  started_at     timestamptz not null default now(),
  finished_at    timestamptz,
  status         text not null default 'running', -- running | success | failed | auth_expired
  from_date      timestamptz,
  to_date        timestamptz,
  rows_fetched   integer,
  rows_upserted  integer,
  error_message  text
);

-- 4. sync_dead_letter: rows that failed validation, parked for inspection.
create table if not exists sync_dead_letter (
  id           bigint generated always as identity primary key,
  run_id       bigint references sync_runs (run_id),
  raw_payload  jsonb not null,
  error        text not null,
  created_at   timestamptz not null default now()
);
