-- s3-102 : une commune conquise peut être échangée au bout de 6 h au lieu de 24 h (décidé par Nataël le 03/12/2026).
-- Réglage : config_jeu 'clans_s3' → ech_conquete_h (24 si le réglage est absent). À passer après s3-101.
begin;
do $$
declare d text;
begin
  select pg_get_functiondef('public.clan_ech_raison(text, uuid)'::regprocedure) into d;
  if position('ech_conquete_h' in d) = 0 then
    d := replace(d, E'  v_repos interval := ', E'  v_prise interval := make_interval(hours => coalesce(clan_cfg_n(''ech_conquete_h''), 24)::integer);   -- s3-102\n  v_repos interval := ');
    d := replace(d, 'interval ''24 hours''', 'v_prise');
    if position('v_prise interval' in d) = 0 or position('24 hours' in d) > 0 then raise exception 'clan_ech_raison : repères introuvables, rien n''a changé'; end if;
    execute d;
  end if;
end $$;
update public.config_jeu set valeur = (valeur::jsonb || '{"ech_conquete_h": 6}'::jsonb)::text where cle = 'clans_s3';
commit;
