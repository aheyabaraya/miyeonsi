-- Generation frame PR 7 (2026-11-30; docs/design/generation-frame/README.md 13.1): the collab site shows the event and
-- option cards of the card stage and accepts two new change kinds.
--   card.set       one model-filled card field (field_path /cards/<card id>/<pointer into the card>), new_value
--                  {op, scene, cardID, cardHash, path, value}
--   card.decision  approve or reject a card (field_path /cards/<card id>), new_value
--                  {op, scene, cardID, cardHash, decision, note?}
-- The developer's `collab pull --accept-cards` writes them into the card queue (agent.db card_candidate: a revision per
-- edited card, then the decisions) and the card promote job writes approved cards into the seed; without the flag the
-- rows are listed and stay `new`. Anon rights are unchanged: insert and read only.
-- NOT APPLIED by the repository tooling: running this migration on the live project is the Founder's step
-- (deployment and migration application wait for a separate approval).
alter table public.collab_changes drop constraint if exists collab_changes_op_check;
alter table public.collab_changes add constraint collab_changes_op_check check (op in (
  'line.set','line.insert','line.delete','line.voiceOff','line.voiceException','scene.set','art.background',
  'art.uploadBackground','art.video','art.portrait','sound.scene','sound.upload','review.decision',
  'card.set','card.decision'));
-- A card change names its card in field_path and carries a small JSON value with the card hash the site was built
-- from (a stale card is refused at pull time). The editable fields are the model-filled ones (db/tools/collab/card_ops.py
-- EDITABLE); the pull checks the exact path, this only bounds the shape.
alter table public.collab_changes drop constraint if exists collab_changes_card_shape;
alter table public.collab_changes add constraint collab_changes_card_shape check (
  op not in ('card.set','card.decision') or (
    new_value ? 'cardID' and new_value ? 'cardHash'
    and new_value->>'cardHash' ~ '^sha256:[0-9a-f]{64}$'
    and field_path = '/cards/' || (new_value->>'cardID') || coalesce(new_value->>'path', '')
    and pg_column_size(new_value) <= 4000
    and (
      (op = 'card.set' and field_path ~ '^/cards/[0-9]{1,9}(/[A-Za-z0-9_.]+)+$'
       and jsonb_typeof(new_value->'value') = 'string' and char_length(new_value->>'value') <= 1000)
      or (op = 'card.decision' and field_path ~ '^/cards/[0-9]{1,9}$'
          and new_value->>'decision' in ('approve','reject')
          and (not new_value ? 'note' or char_length(new_value->>'note') <= 500)))));
