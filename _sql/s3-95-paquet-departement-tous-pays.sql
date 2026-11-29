-- s3-95 : le paquet de département s'ouvre pour tous les pays (cantons, provinces), plus seulement la France
-- Signalé le 29/11. Règle : un département d'au moins 5 communes (exclus : Glaris GL, Bâle-Ville BS, Vianden LVI).
-- Boutique, pass de saison et roue Terra (« département de ton choix »). Prix : le même calcul qu'en France
-- (s3-19), recalculé ici pour les cantons et provinces chers. L'Espagne : prix recalculés dans s3-80.

do $do$
declare d text; a text; b text; n integer;
begin
  -- 1. la boutique
  d := pg_get_functiondef('public.boutique_ouvrir_paquet(text,text)'::regprocedure);
  if position('s3-95' in d) = 0 then
    a := 'or est_etranger(p_departement) then   -- s3-3 : pas encore de paquet de canton';
    b := 'or (select count(*) from communes cc where cc.departement = p_departement) < 5 then   -- s3-95 : tous les pays, 5 communes au moins';
    n := (length(d) - length(replace(d, a, ''))) / length(a);
    if n <> 1 then raise exception 's3-95 : boutique_ouvrir_paquet a changé (% fois)', n; end if;
    execute replace(d, a, b);
  end if;
  -- 2. le pass de saison
  d := pg_get_functiondef('public.pass_ouvrir_paquet(integer,text)'::regprocedure);
  if position('s3-95' in d) = 0 then
    a := E'or est_etranger(p_departement) then\n      raise exception ''Choisis un departement'';';
    b := E'or (select count(*) from communes cc where cc.departement = p_departement) < 5 then   -- s3-95\n      raise exception ''Choisis un departement'';';
    n := (length(d) - length(replace(d, a, ''))) / length(a);
    if n <> 1 then raise exception 's3-95 : pass_ouvrir_paquet a changé (% fois)', n; end if;
    execute replace(d, a, b);
  end if;
end $do$;

-- 3. la roue Terra
create or replace function public.terra_roue_choisir(p_dep text) returns jsonb
language plpgsql security definer set search_path = public as $$
declare v_uid uuid := auth.uid(); v_id bigint;
begin
  if v_uid is null then raise exception 'Non connecte'; end if;
  if p_dep is null or (select count(*) from communes c where c.departement = p_dep) < 5 then   -- s3-95 : tous les pays
    raise exception 'Choisis un département';
  end if;
  perform 1 from joueurs where id = v_uid for update;
  select t.id into v_id from terra_roue_tours t where t.joueur_id = v_uid and t.attente order by t.le limit 1;
  if v_id is null then raise exception 'Pas de paquet de département à choisir'; end if;
  update terra_roue_tours set attente = false, departement = p_dep where id = v_id;
  return jsonb_build_object('lot', 'choix', 'departement', p_dep, 'cartes', terra_donner_codes(v_uid, terra_codes_dep(p_dep)));
end $$;

-- 5 communes d'un département de n'importe quel pays
create or replace function public.terra_codes_dep(p_dep text) returns text[]
language sql volatile security definer set search_path = public as $$
  select coalesce(array_agg(x.code), '{}') from (select c.code from communes c where c.departement = p_dep order by random() limit 5) x;
$$;
revoke all on function public.terra_codes_dep(text) from public, anon, authenticated;

-- 4. les prix (cantons et provinces chers)
select paquet_departement_prix_maj() as departements_plus_chers;
select pc.departement, pc.prix from paquet_departement_prix_cache pc where pays_de(pc.departement) <> 'FR' order by pc.prix desc;
