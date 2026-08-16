create table if not exists public.campsite_watches (
    id uuid primary key default gen_random_uuid(),
    facility_id text not null,
    facility_name text not null,
    campsite_id text,
    start_date date not null,
    end_date date not null,
    email text not null,
    status text not null default 'active' check (status in ('active', 'notified', 'cancelled')),
    created_at timestamptz not null default now(),
    notified_at timestamptz
);

create index if not exists campsite_watches_status_idx on public.campsite_watches (status);
create index if not exists campsite_watches_email_idx on public.campsite_watches (email);

-- No RLS policies: this table is only ever accessed server-side via the
-- service role key, never directly from a browser client.
alter table public.campsite_watches enable row level security;
