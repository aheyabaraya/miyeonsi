-- Manuscript review gate (2026-11-28): a reviewer's pass / reject / edit-and-pass on a generated line candidate
-- is one change row of the new kind `review.decision`. The developer's `collab pull --accept-reviews` applies it
-- through `agentq gate` (decision -> promotion into the manuscript with the seed authority); without that flag
-- the rows are listed and stay `new`. Same anon rights as every other change: insert and read only.
alter table public.collab_changes drop constraint if exists collab_changes_op_check;
alter table public.collab_changes add constraint collab_changes_op_check check (op in (
  'line.set','line.insert','line.delete','line.voiceOff','line.voiceException','scene.set','art.background',
  'art.uploadBackground','art.video','art.portrait','sound.scene','sound.upload','review.decision'));
-- A decision names its candidate in field_path (/candidates/<id>) and carries a small JSON value.
alter table public.collab_changes add constraint collab_changes_review_shape check (
  op <> 'review.decision' or (
    field_path ~ '^/candidates/[0-9]{1,9}$'
    and new_value ? 'candidateID' and new_value ? 'gateKey' and new_value ? 'decision'
    and new_value->>'decision' in ('pass','reject','edit_pass')
    and pg_column_size(new_value) <= 4000));
