-- Grocery Scout (Toronto GTA) — Supabase Database Schema & RLS
-- Paste and run in Supabase Dashboard -> SQL Editor -> New Query

-- 1. Per-user settings (postal code, preferred GTA stores, alert channels)
create table if not exists public.grocery_user_settings (
  user_id uuid primary key references auth.users(id) on delete cascade,
  alert_email text not null,
  telegram_chat_id text,
  postal_code text not null default 'M5V2T6',
  preferred_stores jsonb not null default '[]'::jsonb,
  alert_discount_pct numeric not null default 12 check (alert_discount_pct > 0 and alert_discount_pct < 100),
  updated_at timestamptz not null default now()
);

-- 2. Per-user tracked grocery staples (shopping list)
create table if not exists public.grocery_watchlist (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  name text not null,
  query text not null,
  category text not null default 'Pantry',
  target_unit_price numeric check (target_unit_price is null or target_unit_price > 0),
  preferred_unit text,
  is_paused boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists idx_grocery_watchlist_user_id
  on public.grocery_watchlist (user_id);

-- 3. Shared anonymous GTA flyer & shelf price history (keyed by region + staple query)
create table if not exists public.grocery_price_history (
  id bigint generated always as identity primary key,
  item_key text not null,
  postal_prefix text not null default 'M5V',
  merchant text not null,
  item_name text not null,
  price numeric not null check (price > 0),
  unit_price numeric check (unit_price is null or unit_price > 0),
  unit_label text,
  is_flyer boolean not null default true,
  sale_story text,
  valid_from timestamptz,
  valid_to timestamptz,
  image_url text,
  checked_at timestamptz not null default now(),
  details jsonb
);

create index if not exists idx_grocery_price_history_item_checked
  on public.grocery_price_history (item_key, checked_at);

-- =====================================================================
-- Row-Level Security (RLS)
-- =====================================================================

alter table public.grocery_user_settings enable row level security;
alter table public.grocery_watchlist enable row level security;
alter table public.grocery_price_history enable row level security;

drop policy if exists "Users manage own grocery settings" on public.grocery_user_settings;
create policy "Users manage own grocery settings"
  on public.grocery_user_settings for all
  to authenticated
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

drop policy if exists "Users manage own grocery watchlist" on public.grocery_watchlist;
create policy "Users manage own grocery watchlist"
  on public.grocery_watchlist for all
  to authenticated
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

drop policy if exists "Anyone can read shared GTA grocery prices" on public.grocery_price_history;
create policy "Anyone can read shared GTA grocery prices"
  on public.grocery_price_history for select
  to anon, authenticated
  using (true);

grant usage on schema public to anon, authenticated, service_role;
grant select, insert, update, delete on public.grocery_user_settings to authenticated, service_role;
grant select, insert, update, delete on public.grocery_watchlist to authenticated, service_role;
grant select on public.grocery_price_history to anon, authenticated;
grant all on public.grocery_price_history to service_role;
grant usage, select on all sequences in schema public to authenticated, service_role;
