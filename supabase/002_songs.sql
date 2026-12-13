-- «Таверна», раздел «Песни» (13.12.2026): песни, по которым Юля учит английский, — английский и русский построчно.
-- Тексты песен — только здесь, в её базе (RLS), не в открытом репозитории; вносит Claude файлом «— данные» (tools/songs.py).
create table if not exists t_songs (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users on delete cascade,
  title text not null,
  artist text not null default '',
  lines jsonb not null default '[]',  -- [{"e":англ,"r":рус} | {"s":подпись части} | {"g":1} промежуток]
  created_at timestamptz not null default now(),
  unique (user_id, title, artist)
);
alter table t_songs enable row level security;
drop policy if exists own on t_songs;
create policy own on t_songs for all to authenticated using (user_id = auth.uid()) with check (user_id = auth.uid());
