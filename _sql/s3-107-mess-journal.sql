-- s3-107 (6/12/2026) : le fil du Mess (idée d'ASMFCB : « comme avec la roue, un tableau qui dit qui a gagné quoi »).
-- Les gros lots des trois jeux sur 7 jours (la machine tourne peu : 2 triples en 48 h au 6/12),
-- et la journée du joueur au Mess. Lecture seule. Appelé par le jeu (patch589).
--   gros lots : machine = un triple ; Recensement = parfait ; 421 = 421 du premier coup, trois as, 4 2 1

create or replace function public.mess_journal()
 returns jsonb language sql stable security definer set search_path to 'public'
as $function$
  with lots as (
    select t.joueur_id, 'machine'::text as jeu, t.lot as res, t.gain, t.le
      from mess_tirages t
     where t.le > now() - interval '7 days' and t.lot in ('couronne', 'bombe', 'forteresse', 'fonderie', 'lingot', 'blason')
    union all
    select r.joueur_id, 'rec', r.resultat, r.gain, coalesce(r.fini_le, r.le)
      from mess_rec_parties r
     where not r.en_cours and r.resultat = 'parfait' and coalesce(r.fini_le, r.le) > now() - interval '7 days'
    union all
    select d.joueur_id, 'des', d.resultat, d.gain, coalesce(d.fini_le, d.le)
      from mess_421_parties d
     where not d.en_cours and d.resultat in ('421sec', 'as', '421') and coalesce(d.fini_le, d.le) > now() - interval '7 days'),
  jour as (
    select t.mise, t.gain from mess_tirages t where t.joueur_id = auth.uid() and t.jour = (now() at time zone 'Europe/Paris')::date
    union all
    select r.mise, r.gain from mess_rec_parties r where r.joueur_id = auth.uid() and not r.en_cours and r.jour = (now() at time zone 'Europe/Paris')::date
    union all
    select d.mise, d.gain from mess_421_parties d where d.joueur_id = auth.uid() and not d.en_cours and d.jour = (now() at time zone 'Europe/Paris')::date)
  select jsonb_build_object(
    'lots', coalesce((select jsonb_agg(jsonb_build_object('pseudo', j.pseudo, 'jeu', x.jeu, 'res', x.res, 'gain', coalesce(x.gain, '{}'::jsonb), 'le', x.le) order by x.le desc)
                        from (select * from lots order by le desc limit 8) x join joueurs j on j.id = x.joueur_id), '[]'::jsonb),
    'semaine', (select count(*) from lots),
    'moi', (select jsonb_build_object('parties', count(*), 'tickets', coalesce(sum(mise), 0),
                                      'tp', coalesce(sum((gain->>'tp')::numeric), 0), 'energie', coalesce(sum((gain->>'energie')::numeric), 0),
                                      'lingots', coalesce(sum((gain->>'lingots')::numeric), 0), 'terra', coalesce(sum((gain->>'terra')::numeric), 0))
              from jour));
$function$;
grant execute on function public.mess_journal() to authenticated;
