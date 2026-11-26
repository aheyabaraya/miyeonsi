create table public.collab_changes (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  batch_id uuid not null,
  chapter text not null check (chapter ~ '^ev[.]2024-(03|05|07|10)[.][a-z]+$' and char_length(chapter) <= 40),
  -- Scene IDs are either the chapter's entry/ending (ev.2024-03.opening.entry) or a beat (m03.b5).
  scene_id text not null check (scene_id ~ '^(ev[.]2024-(03|05|07|10)[.][a-z]+[.](entry|ending)|m(03|05|07|10)[.]b[0-9]{1,2})$' and char_length(scene_id) <= 80),
  op text not null check (op in ('line.set','line.insert','line.delete','line.voiceOff','line.voiceException','scene.set','art.background','art.uploadBackground','art.video','art.portrait','sound.scene','sound.upload')),
  field_path text check (field_path is null or (char_length(field_path) <= 200 and field_path ~ '^(/[A-Za-z0-9_@.-]+)+$')),
  old_value jsonb,
  new_value jsonb check (new_value is null or pg_column_size(new_value) <= 8000),
  author text not null check (char_length(author) between 1 and 40),
  note text check (char_length(note) <= 500),
  status text not null default 'new' check (status in ('new','delivered','rejected')),
  delivered_at timestamptz,
  delivered_ref text,
  -- The scene belongs to the chapter: same event prefix (entry/ending) or same month (beats).
  check (scene_id like chapter || '.%' or substr(scene_id, 2, 2) = substr(chapter, 9, 2))
);
create index collab_changes_new_id on public.collab_changes (id) where status = 'new';
create index collab_changes_chapter_created on public.collab_changes (chapter, created_at desc);

create table public.collab_uploads (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  batch_id uuid not null,
  kind text not null check (kind in ('image','video','audio')),
  storage_path text not null check (storage_path ~ '^uploads/[0-9]{4}-[0-9]{2}-[0-9]{2}/[0-9a-f-]{36}[.](jpg|jpeg|png|webp|webm|mp4|ogg)$'),
  bytes int check (bytes >= 0 and ((kind='image' and bytes <= 4194304) or (kind='video' and bytes <= 41943040) or (kind='audio' and bytes <= 15728640))),
  mime text,
  author text not null check (char_length(author) between 1 and 40),
  rights jsonb not null check (rights->>'rightsStatus' in ('unknown','private_only')),
  status text not null default 'new' check (status in ('new','delivered','rejected')),
  delivered_at timestamptz,
  delivered_ref text
);
create index collab_uploads_batch on public.collab_uploads (batch_id);

alter table public.collab_changes enable row level security;
alter table public.collab_uploads enable row level security;
create policy collab_changes_anon_insert on public.collab_changes for insert to anon with check (status='new' and delivered_at is null and delivered_ref is null);
create policy collab_changes_anon_select on public.collab_changes for select to anon using (true);
create policy collab_uploads_anon_insert on public.collab_uploads for insert to anon with check (status='new' and delivered_at is null and delivered_ref is null);
create policy collab_uploads_anon_select on public.collab_uploads for select to anon using (true);

create function public.collab_daily_cap() returns trigger language plpgsql set search_path = public as $$
begin
  perform pg_advisory_xact_lock(hashtext('miyeonsi_collab_daily_cap'));
  new.created_at := now();
  if tg_table_name = 'collab_changes' then
    if (select count(*) from public.collab_changes where created_at >= date_trunc('day', now() at time zone 'UTC') at time zone 'UTC') >= 2000 then
      raise exception 'daily change cap reached';
    end if;
    if (select count(*) from public.collab_changes where batch_id = new.batch_id) >= 300 then
      raise exception 'batch change cap reached';
    end if;
  else
    if (select count(*) from public.collab_uploads where created_at >= date_trunc('day', now() at time zone 'UTC') at time zone 'UTC') >= 200 then
      raise exception 'daily upload cap reached';
    end if;
  end if;
  return new;
end $$;
create trigger collab_changes_cap before insert on public.collab_changes for each row execute function public.collab_daily_cap();
create trigger collab_uploads_cap before insert on public.collab_uploads for each row execute function public.collab_daily_cap();

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('collab-uploads','collab-uploads',true,41943040,array['image/jpeg','image/png','image/webp','video/webm','video/mp4','audio/ogg'])
on conflict (id) do update set public=excluded.public, file_size_limit=excluded.file_size_limit, allowed_mime_types=excluded.allowed_mime_types;
-- storage.objects already has RLS enabled on hosted Supabase (and is not owned by the migration role).
create policy collab_upload_object_insert on storage.objects for insert to anon
with check (bucket_id='collab-uploads' and name ~ '^uploads/[0-9]{4}-[0-9]{2}-[0-9]{2}/[0-9a-f-]{36}[.](jpg|jpeg|png|webp|webm|mp4|ogg)$');
