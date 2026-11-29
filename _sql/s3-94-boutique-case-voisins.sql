-- s3-94 : la boutique tournante réserve chaque jour une case aux pays voisins
-- (demande d'Arkhannou et d'ASMFCB : acheter des cartes de Suisse, Belgique, Luxembourg, puis Espagne).
-- La case remplace une carte commune française (4 cartes du jour, comme avant).
-- Le pays est tiré au hasard parmi ceux déjà entrés dans le jeu (l'Espagne y entre toute seule lundi),
-- puis une commune commune ou peu commune de ce pays qui manque au joueur.
-- Réglage : boutique_tournante.jour_voisin (1 par défaut, 0 pour revenir à 100 % France).
-- Les vitrines déjà tirées aujourd'hui ne changent pas : effet au prochain tirage (demain).

create or replace function public.bt_tirer(p_uid uuid, p_periode text)
 returns void language plpgsql security definer set search_path = public as $function$
declare
  v_debut date := bt_debut(p_periode);
  v_tiers text[] := case p_periode when 'jour' then array['commun', 'peucommun'] else array['rare', 'epique', 'legendaire'] end;
  v_t text;
  v_n integer;
  v_case integer := 0;
  v_min integer := bt_reglage('remise_min')::integer;
  v_max integer := bt_reglage('remise_max')::integer;
  v_vois integer := case when p_periode = 'jour' then greatest(0, coalesce(bt_reglage('jour_voisin')::integer, 1)) else 0 end;   -- s3-94
  v_pays text;
  r record;
begin
  -- verrou par joueur : deux onglets ouverts ne tirent pas deux vitrines
  perform pg_advisory_xact_lock(hashtext('bt_tirer' || p_uid::text || p_periode));
  if exists (select 1 from boutique_vitrine v where v.joueur_id = p_uid and v.periode = p_periode and v.debut = v_debut) then
    return;
  end if;
  -- s3-94 : un pays voisin entré dans le jeu, tiré au hasard
  if v_vois > 0 then
    select d.p into v_pays from (select distinct pays_de(x.departement) p from (select distinct departement from communes) x) d
     where d.p <> 'FR' order by md5(p_uid::text || v_debut::text || d.p) limit 1;
    if v_pays is null then v_vois := 0; end if;
  end if;
  foreach v_t in array v_tiers loop
    v_n := coalesce(bt_reglage((case p_periode when 'jour' then 'jour_' else 'semaine_' end) || v_t)::integer, 0);
    if v_t = 'commun' then v_n := greatest(0, v_n - v_vois); end if;   -- s3-94 : la case voisine remplace une commune
    for r in
      select c.code
        from communes c
       where c.tier = v_t and not est_etranger(c.departement)   -- s3-3
         and not exists (select 1 from terra_collection t
                          where t.joueur_id = p_uid and t.commune_code = c.code and t.exemplaires > 0)
       order by md5(p_uid::text || v_debut::text || p_periode || c.code)
       limit v_n
    loop
      v_case := v_case + 1;
      insert into boutique_vitrine(joueur_id, periode, debut, case_n, commune_code, base, remise, prix)
      select p_uid, p_periode, v_debut, v_case, r.code, b.base, m.remise, round(b.base * (100 - m.remise) / 100.0)::integer
        from (select bt_reglage('prix_' || v_t)::integer as base) b,
             (select v_min + 10 * (abs(hashtext(p_uid::text || v_debut::text || r.code)::bigint) % ((v_max - v_min) / 10 + 1)) as remise) m;
    end loop;
  end loop;
  -- s3-94 : la case des pays voisins (commune ou peu commune qui manque au joueur)
  if v_vois > 0 then
    for r in
      select c.code, c.tier
        from communes c
       where c.departement in (select x.departement from (select distinct departement from communes) x where pays_de(x.departement) = v_pays)
         and c.tier in ('commun', 'peucommun')
         and not exists (select 1 from terra_collection t
                          where t.joueur_id = p_uid and t.commune_code = c.code and t.exemplaires > 0)
       order by md5(p_uid::text || v_debut::text || 'voisin' || c.code)
       limit v_vois
    loop
      v_case := v_case + 1;
      insert into boutique_vitrine(joueur_id, periode, debut, case_n, commune_code, base, remise, prix)
      select p_uid, p_periode, v_debut, v_case, r.code, b.base, m.remise, round(b.base * (100 - m.remise) / 100.0)::integer
        from (select bt_reglage('prix_' || r.tier)::integer as base) b,
             (select v_min + 10 * (abs(hashtext(p_uid::text || v_debut::text || r.code)::bigint) % ((v_max - v_min) / 10 + 1)) as remise) m;
    end loop;
  end if;
  -- ménage : les vitrines de plus de 3 semaines
  if random() < 0.05 then delete from boutique_vitrine where debut < (now() at time zone 'Europe/Paris')::date - 21; end if;
end;
$function$;
