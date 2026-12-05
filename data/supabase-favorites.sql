-- Ejecutar una sola vez en Supabase > SQL Editor.
create table if not exists public.book_favorites (
  user_id uuid not null references auth.users(id) on delete cascade,
  book_id text not null,
  created_at timestamptz not null default now(),
  primary key (user_id, book_id)
);

alter table public.book_favorites enable row level security;

drop policy if exists "Users can read their own book favorites" on public.book_favorites;
create policy "Users can read their own book favorites"
on public.book_favorites for select
to authenticated
using (auth.uid() = user_id);

drop policy if exists "Users can add their own book favorites" on public.book_favorites;
create policy "Users can add their own book favorites"
on public.book_favorites for insert
to authenticated
with check (auth.uid() = user_id);

drop policy if exists "Users can remove their own book favorites" on public.book_favorites;
create policy "Users can remove their own book favorites"
on public.book_favorites for delete
to authenticated
using (auth.uid() = user_id);

grant select, insert, delete on public.book_favorites to authenticated;
