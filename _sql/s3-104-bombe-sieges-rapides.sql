-- s3-104 : dans une zone soufflée par une bombe, les longs sièges vont plus vite (décidé par Nataël le 03/12/2026,
-- idée d'Arkhannou et de H34VEN). Événement de la dernière semaine de la saison 3 : du dimanche 6/12 à 10 h à la fin de la saison.
--   La durée minimale d'un long siège (config 'siege' → duree_long_min) est multipliée par « bombe_duree_mult » (0,8 : 20 % plus
--   rapide) tant que la commune assiégée est dans le souffle d'une bombe, à partir de « bombe_duree_depuis ».
--   Sans ces deux réglages, ou avant la date, rien ne change. Le +15 % de dégâts (bombe_mult) reste.
--   siege_duree_long(code, rareté) remplace siege_tier_n('duree_long_min', rareté) dans siege_plafond, siege_chute, siege_vue,
--   siege_apercu et tableau_front.
-- Pour arrêter : enlever bombe_duree_depuis du réglage 'siege' (ou mettre bombe_duree_mult à 1).
begin;

create or replace function public.siege_duree_long(p_code text, p_tier text)
 returns numeric
 language plpgsql stable security definer set search_path to 'public'
as $function$
declare
  v_d numeric := siege_tier_n('duree_long_min', p_tier);
  v_m numeric := (siege_cfg() ->> 'bombe_duree_mult')::numeric;
  v_de timestamptz := nullif(siege_cfg() ->> 'bombe_duree_depuis', '')::timestamptz;
begin
  if v_d is null or v_m is null or v_m <= 0 or v_m >= 1 or v_de is null or now() < v_de then return v_d; end if;
  if exists (select 1 from bombes z join communes c on c.code = p_code
              where z.fin > now() and dist_km(z.lat, z.lon, c.latitude, c.longitude) <= z.rayon_km) then
    return v_d * v_m;
  end if;
  return v_d;
end;
$function$;
revoke all on function public.siege_duree_long(text, text) from public, anon, authenticated;

do $$
declare d text; f text; a text; b text;
begin
  for f, a, b in values
      ('public.siege_plafond(bigint)', 'siege_tier_n(''duree_long_min'', s.tier)', 'siege_duree_long(s.commune_code, s.tier)'),
      ('public.siege_chute(bigint)',   'siege_tier_n(''duree_long_min'', s.tier)', 'siege_duree_long(s.commune_code, s.tier)'),
      ('public.siege_vue(bigint)',     'siege_tier_n(''duree_long_min'', s.tier)', 'siege_duree_long(s.commune_code, s.tier)'),
      ('public.tableau_front()',       'siege_tier_n(''duree_long_min'', s.tier)', 'siege_duree_long(s.commune_code, s.tier)'),
      ('public.siege_apercu(text)',    'siege_tier_n(''duree_long_min'', c.tier)', 'siege_duree_long(c.code, c.tier)')
  loop
    select pg_get_functiondef(f::regprocedure) into d;
    if position('siege_duree_long' in d) > 0 then continue; end if;
    if position(a in d) = 0 then raise exception '% : repère introuvable, rien n''a changé', f; end if;
    execute replace(d, a, b);
  end loop;
end $$;

-- l'événement : 20 % plus rapide, à partir du dimanche 6 décembre 2026 à 10 h (heure de Paris)
update public.config_jeu
   set valeur = (valeur::jsonb || '{"bombe_duree_mult": 0.8, "bombe_duree_depuis": "2026-12-06T10:00:00+01:00"}'::jsonb)::text
 where cle = 'siege';

commit;
