-- s3-98 (01/12/2026) : Monaco compte pour le score comme un département de 10 communes (décision de Nataël)
-- Le bonus de département est au prorata de la taille jusqu'à 20 communes : Monaco (1 commune) ne valait que 1/20, ≈ 42 points.
-- Avec 10 : 1 400 × 0,6 × 10/20 = 420. Réglage score_s2.taille_force (par code de département).
create or replace function public.score_taille(p_dep text, p_taille numeric) returns numeric
language sql stable security definer set search_path = public as $$
  select coalesce((select (c.valeur::jsonb -> 'taille_force' ->> p_dep)::numeric from config_jeu c where c.cle = 'score_s2'), p_taille);
$$;
do $do$
declare f text; d text; a text := 'd.taille / coalesce(score_reglage(''prorata_communes''), 20)';
begin
  foreach f in array array['public.front_territoires()', 'public.mon_score_detail()'] loop
    d := pg_get_functiondef(f::regprocedure);
    if position('score_taille(' in d) = 0 then
      execute replace(d, a, 'score_taille(d.departement, d.taille) / coalesce(score_reglage(''prorata_communes''), 20)');
    end if;
  end loop;
end $do$;
update config_jeu set valeur = ((valeur::jsonb) || '{"taille_force": {"MCO": 10}}')::text where cle = 'score_s2';
