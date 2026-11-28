-- Event table (2026-11-28): the change store no longer lists the four prototype events in its constraints.
-- A chapter is any design event of docs/design/scene-fill/event-table.json (ev.<year>-<month>.<name>[.<name>...]),
-- a scene is its entry/ending or a beat (m<NN>.b<K>, NN = the event's beat prefix: the month for the common events,
-- the heroine's number for a heroine_short event such as ev.2024-03.m12.meet). Found by the new-heroine cycle: the
-- site's first review decision for ev.2024-03.m12.meet failed with `collab_changes_chapter_check` (HTTP 400).
-- Anon rights are unchanged (insert and read only).
alter table public.collab_changes drop constraint if exists collab_changes_chapter_check;
alter table public.collab_changes drop constraint if exists collab_changes_scene_id_check;
alter table public.collab_changes drop constraint if exists collab_changes_check;
alter table public.collab_changes add constraint collab_changes_chapter_check check (
  chapter ~ '^ev[.]2024-[0-9]{2}([.][a-z0-9]+)+$' and char_length(chapter) <= 40);
alter table public.collab_changes add constraint collab_changes_scene_id_check check (
  scene_id ~ '^(ev[.]2024-[0-9]{2}([.][a-z0-9]+)+[.](entry|ending)|m[0-9]{2}[.]b[0-9]{1,2})$' and char_length(scene_id) <= 80);
-- The scene belongs to the chapter: same event prefix (entry/ending), the month's beats of a month event, or the
-- beat prefix named inside the chapter ID (ev.2024-03.m12.meet holds m12.b1).
alter table public.collab_changes add constraint collab_changes_scene_in_chapter check (
  scene_id like chapter || '.%'
  or substr(scene_id, 2, 2) = substr(chapter, 9, 2)
  or chapter like '%.' || split_part(scene_id, '.', 1) || '.%');
