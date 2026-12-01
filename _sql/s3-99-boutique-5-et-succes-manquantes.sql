-- s3-99 (01/12/2026)
-- 1) Boutique Terra : 5 paquets par jour au lieu de 3 (demande d'ASMFCB, décision de Nataël). Réglage config_jeu 'boutique_paquets_max'.
-- 2) Succès : la liste des communes jamais découvertes d'un département (idée de D.C.A).
insert into config_jeu (cle, valeur) values ('boutique_paquets_max', '5')
  on conflict (cle) do update set valeur = excluded.valeur;
create or replace function public.boutique_paquets_max() returns integer
language sql stable security definer set search_path = public as $$
  select coalesce((select valeur::integer from config_jeu where cle = 'boutique_paquets_max'), 3);
$$;
do $do$
declare f text; d text;
begin
  foreach f in array array['public.boutique_ouvrir_collection(text)', 'public.boutique_ouvrir_paquet(text,text)'] loop
    d := pg_get_functiondef(f::regprocedure);
    if position('boutique_paquets_du_jour(v_uid) >= 3 then' in d) > 0 then
      d := replace(d, 'boutique_paquets_du_jour(v_uid) >= 3 then', 'boutique_paquets_du_jour(v_uid) >= boutique_paquets_max() then');
      d := replace(d, $q$raise exception 'Tu as deja achete 3 paquets en boutique aujourd''hui';$q$,
                      $q$raise exception 'Tu as deja achete % paquets en boutique aujourd''hui', boutique_paquets_max();$q$);
      execute d;
    end if;
  end loop;
  d := pg_get_functiondef('public.boutique()'::regprocedure);
  if position($q$'paquets_max', 3,$q$ in d) > 0 then
    execute replace(d, $q$'paquets_max', 3,$q$, $q$'paquets_max', boutique_paquets_max(),$q$);
  end if;
end $do$;

create or replace function public.succes_manquantes(p_dep text)
returns table(code text, nom text, tier text)
language sql stable security definer set search_path = public as $$
  select c.code, c.nom, c.tier from communes c
   where c.departement = p_dep and auth.uid() is not null
     and not exists (select 1 from communes_vues cv where cv.commune_code = c.code and cv.joueur_id = auth.uid())
   order by c.nom limit 200;
$$;
revoke all on function public.succes_manquantes(text) from public, anon;
grant execute on function public.succes_manquantes(text) to authenticated;
