-- Extensión del perfil privado general de El Quiosco.
-- Ejecutar en Supabase SQL Editor después del esquema de favoritos.
create table if not exists public.user_profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  display_name text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
alter table public.user_profiles enable row level security;
drop policy if exists "Users can view their own profile" on public.user_profiles;
create policy "Users can view their own profile" on public.user_profiles for select to authenticated using (auth.uid() = id);
drop policy if exists "Users can create their own profile" on public.user_profiles;
create policy "Users can create their own profile" on public.user_profiles for insert to authenticated with check (auth.uid() = id);
drop policy if exists "Users can update their own profile" on public.user_profiles;
create policy "Users can update their own profile" on public.user_profiles for update to authenticated using (auth.uid() = id) with check (auth.uid() = id);
grant select, insert, update on public.user_profiles to authenticated;

create table if not exists public.user_saved_items (
  id bigint generated always as identity primary key,
  user_id uuid not null references auth.users(id) on delete cascade,
  item_type text not null check (item_type in ('book','article','film','other')),
  item_id text not null,
  title text not null,
  item_url text,
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  unique(user_id,item_type,item_id)
);
alter table public.user_saved_items enable row level security;
drop policy if exists "Users can manage only their saved items" on public.user_saved_items;
create policy "Users can manage only their saved items" on public.user_saved_items for all to authenticated using (auth.uid() = user_id) with check (auth.uid() = user_id);
grant select, insert, update, delete on public.user_saved_items to authenticated;
