-- Ejecutar una sola vez en Supabase SQL Editor.
-- El catálogo y los episodios son públicos; los seguimientos son privados por usuario.
create table if not exists public.podcast_follows (
  user_id uuid not null references auth.users(id) on delete cascade,
  podcast_id text not null,
  created_at timestamptz not null default now(),
  primary key (user_id, podcast_id)
);

alter table public.podcast_follows enable row level security;

drop policy if exists "Users can view their podcast follows" on public.podcast_follows;
create policy "Users can view their podcast follows"
  on public.podcast_follows for select to authenticated
  using (auth.uid() = user_id);

drop policy if exists "Users can follow podcasts" on public.podcast_follows;
create policy "Users can follow podcasts"
  on public.podcast_follows for insert to authenticated
  with check (auth.uid() = user_id);

drop policy if exists "Users can unfollow podcasts" on public.podcast_follows;
create policy "Users can unfollow podcasts"
  on public.podcast_follows for delete to authenticated
  using (auth.uid() = user_id);

grant select, insert, delete on public.podcast_follows to authenticated;
