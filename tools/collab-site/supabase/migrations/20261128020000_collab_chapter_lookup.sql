-- Chapter rule as data (2026-11-28, db.tools.register / `python3 -m db.tools.collab chapters`).
-- The change store used to carry the events in its CHECK constraints: the four prototype events, then a loosened
-- pattern after the first review decision for a new heroine event failed with HTTP 400. The rule is now one row per
-- event of docs/design/scene-fill/event-table.json in `collab_chapters`. A change is accepted only for a registered
-- chapter, and only for a scene of that chapter (an entry/ending named after the chapter, or a beat with the chapter's
-- beat prefix). Registering an event adds a row with `collab chapters sync --apply`; it never needs a migration again.
-- Anon rights are unchanged on the change store (insert and read only) and read-only on the lookup.
-- NOT APPLIED by the repository tooling: running this migration is the commander's or Founder's step.
-- Check the deployed state against the event table with `python3 -m db.tools.collab chapters check --remote`.

create table public.collab_chapters (
  chapter text primary key check (chapter ~ '^ev[.][0-9]{4}-[0-9]{2}([.][a-z0-9]+)+$' and char_length(chapter) <= 40),
  beat_prefix text not null check (beat_prefix ~ '^m[0-9]{2}$'),
  kind text not null check (kind in ('common_slots', 'heroine_short')),
  game_event_id text not null check (char_length(game_event_id) <= 60),
  month_key text not null check (month_key ~ '^[0-9]{4}-[0-9]{2}$')
);
alter table public.collab_chapters enable row level security;
create policy collab_chapters_anon_select on public.collab_chapters for select to anon using (true);
revoke insert, update, delete, truncate on public.collab_chapters from anon, authenticated;
grant select on public.collab_chapters to anon;

-- Rows of the event table at this migration (generated: `python3 -m db.tools.collab chapters sql`).
-- Later events are added by `collab chapters sync --apply`, not by editing this file.
insert into public.collab_chapters (chapter, beat_prefix, kind, game_event_id, month_key) values
  ('ev.2024-03.opening', 'm03', 'common_slots', 'p3.common.m03', '2024-03'),
  ('ev.2024-05.festival', 'm05', 'common_slots', 'p3.common.m05', '2024-05'),
  ('ev.2024-07.summer', 'm07', 'common_slots', 'p3.common.m07', '2024-07'),
  ('ev.2024-10.exam', 'm10', 'common_slots', 'p3.common.m10', '2024-10'),
  ('ev.2024-04.m16.meet', 'm16', 'heroine_short', 'p3.m16.meet', '2024-04')
on conflict (chapter) do update set beat_prefix = excluded.beat_prefix, kind = excluded.kind, game_event_id = excluded.game_event_id, month_key = excluded.month_key;

-- Change store: shape checks stay (any year, bounded length), the exact list moves to the lookup.
alter table public.collab_changes drop constraint if exists collab_changes_chapter_check;
alter table public.collab_changes drop constraint if exists collab_changes_scene_id_check;
alter table public.collab_changes drop constraint if exists collab_changes_scene_in_chapter;
alter table public.collab_changes add constraint collab_changes_chapter_check check (
  chapter ~ '^ev[.][0-9]{4}-[0-9]{2}([.][a-z0-9]+)+$' and char_length(chapter) <= 40);
alter table public.collab_changes add constraint collab_changes_scene_id_check check (
  scene_id ~ '^(ev[.][0-9]{4}-[0-9]{2}([.][a-z0-9]+)+[.](entry|ending)|m[0-9]{2}[.]b[0-9]{1,2})$' and char_length(scene_id) <= 80);
-- A change names a registered chapter. NOT VALID enforces it for new rows without failing on rows stored earlier;
-- run `alter table public.collab_changes validate constraint collab_changes_chapter_registered;` once those are reviewed.
alter table public.collab_changes add constraint collab_changes_chapter_registered
  foreign key (chapter) references public.collab_chapters (chapter) not valid;

-- The scene belongs to the chapter: its entry/ending carries the chapter ID, a beat carries the chapter's beat prefix
-- (m03 for the March event, m16 for ev.2024-04.m16.meet). Read from the same lookup, so it needs no list of its own.
create function public.collab_scene_in_chapter() returns trigger language plpgsql set search_path = public as $$
declare prefix text;
begin
  select beat_prefix into prefix from public.collab_chapters where chapter = new.chapter;
  if prefix is null then
    raise exception 'chapter % is not registered', new.chapter using errcode = '23503';
  end if;
  if not (new.scene_id like new.chapter || '.%' or split_part(new.scene_id, '.', 1) = prefix) then
    raise exception 'scene % does not belong to chapter %', new.scene_id, new.chapter using errcode = '23514';
  end if;
  return new;
end $$;
create trigger collab_changes_scene_rule before insert on public.collab_changes for each row execute function public.collab_scene_in_chapter();
