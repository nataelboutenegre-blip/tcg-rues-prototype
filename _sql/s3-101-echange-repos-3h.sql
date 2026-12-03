-- s3-101 : une commune qui vient d'être échangée peut repartir au bout de 3 h au lieu de 48 h (décidé par Nataël le 03/12/2026,
-- demande d'Arkhannou : la diplomatie entre clans attendait deux jours pour faire suivre une commune au bon membre).
-- Le délai devient un réglage : config_jeu 'clans_s3' → ech_repos_h (48 si le réglage est absent).
-- Inchangé : 24 h après une conquête, 48 h d'ancienneté dans le clan, les limites d'échanges par jour.
begin;

do $$
declare d text;
begin
  select pg_get_functiondef('public.clan_ech_raison(text, uuid)'::regprocedure) into d;
  if position('ech_repos_h' in d) = 0 then
    d := replace(d, 'declare p possessions%rowtype; h integer;',
                    'declare p possessions%rowtype; h integer;' || E'\n  v_repos interval := make_interval(hours => coalesce(clan_cfg_n(''ech_repos_h''), 48)::integer);   -- s3-101');
    d := replace(d, 'interval ''48 hours''', 'v_repos');
    if position('v_repos interval' in d) = 0 or position('48 hours' in d) > 0 then raise exception 'clan_ech_raison : repères introuvables, rien n''a changé'; end if;
    execute d;
  end if;
end $$;

update public.config_jeu set valeur = (valeur::jsonb || '{"ech_repos_h": 3}'::jsonb)::text where cle = 'clans_s3';

commit;
