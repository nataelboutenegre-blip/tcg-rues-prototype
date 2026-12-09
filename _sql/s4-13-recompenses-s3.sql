-- ===========================================================================
--  s4-13 — les récompenses de fin de saison 3 (clôture le 13/12/2026 à 10 h, Paris)
--  Installe le calcul et l'attribution. NE DONNE RIEN : l'attribution se lance
--  le jour J, juste avant la clôture, par recompenses_s3_attribuer(true).
--  Même principe que la saison 2 (s3-14), adapté à la saison 3 :
--   - podium (podium-1, -2, -3) et top 10 : ordre du palmarès, exclus retirés ;
--     les trois premiers reçoivent la Collection Lauriers · S3 (skin + dos,
--     or / argent / bronze), jamais en vente ;
--   - clans : le classement de la saison 3 (points des 5 meilleurs membres
--     actifs, comme clans_classement) ; badge « clan champion » pour les membres
--     du 1er présents depuis 7 jours, lauriers pour les trois premiers clans ;
--   - 13 distinctions, une par joueur. Trois changent de source, parce que les
--     combats de la saison 2 n'existent plus : le Rempart compte les sièges
--     repoussés, le Gardien l'énergie mise en défense, et le Mécène (lingots
--     donnés au coffre du clan) remplace le Rebelle (plus de rébellions) ;
--   - seigneurs (département, canton ou province tenu à 50 % ou plus) et maîtres
--     de région (le bonus de région du score, calcul de front_territoires) ;
--   - assiégeants : tous ceux qui ont tenu une commune du Front en saison 3
--     (badge + 1 paquet Terra, une seule fois).
--  Rejouable. Contrôle (dernière requête) : la simulation, rien n'est écrit.
-- ===========================================================================

-- ---------- la Collection Lauriers · S3 : trois métaux, hors vente ----------
insert into public.euros_articles (id, type, nom, description, prix_centimes, reserve_og, saison, actif, ordre, contenu) values
  ('skin-podium-s3-or',     'skin', 'Skin Lauriers d''or · S3',     'Réservé au champion de la saison 3',      350, false, null, false, 297, null),
  ('skin-podium-s3-argent', 'skin', 'Skin Lauriers d''argent · S3', 'Réservé au vice-champion de la saison 3', 350, false, null, false, 298, null),
  ('skin-podium-s3-bronze', 'skin', 'Skin Lauriers de bronze · S3', 'Réservé au 3e de la saison 3',            350, false, null, false, 299, null),
  ('dos-podium-s3-or',      'dos',  'Dos Lauriers d''or · S3',      'Réservé au champion de la saison 3',      350, false, null, false, 197, null),
  ('dos-podium-s3-argent',  'dos',  'Dos Lauriers d''argent · S3',  'Réservé au vice-champion de la saison 3', 350, false, null, false, 198, null),
  ('dos-podium-s3-bronze',  'dos',  'Dos Lauriers de bronze · S3',  'Réservé au 3e de la saison 3',            350, false, null, false, 199, null),
  ('pack-podium-s3-or',     'collection', 'Collection Lauriers d''or · S3',     'Le skin et le dos du champion de la saison 3 : un seul exemplaire',      350, false, null, false, 287, array['dos-podium-s3-or', 'skin-podium-s3-or']),
  ('pack-podium-s3-argent', 'collection', 'Collection Lauriers d''argent · S3', 'Le skin et le dos du vice-champion de la saison 3 : un seul exemplaire', 350, false, null, false, 288, array['dos-podium-s3-argent', 'skin-podium-s3-argent']),
  ('pack-podium-s3-bronze', 'collection', 'Collection Lauriers de bronze · S3', 'Le skin et le dos du 3e de la saison 3 : un seul exemplaire',            350, false, null, false, 289, array['dos-podium-s3-bronze', 'skin-podium-s3-bronze'])
on conflict (id) do update set nom = excluded.nom, description = excluded.description, contenu = excluded.contenu, actif = false;

-- ---------- les chiffres des 13 distinctions de la saison 3 ----------
create or replace function public.recompenses_s3_chiffres()
 returns table(badge text, joueur_id uuid, valeur integer)
 language sql stable security definer set search_path to 'public'
as $$
  with d as (select debut from saisons where id = 'saison-3'),
  chiffres as (
    -- 🗺️ conquêtes de la saison
    select 'conquerant'::text as badge, j.acteur as jid, count(*)::int as v
      from journal j, d where j.type = 'conquete' and j.acteur is not null and j.cree_le >= d.debut group by j.acteur
    -- 🛡️ sièges repoussés
    union all select 'rempart', v.joueur_id, count(*)::int
      from front_victoires v where v.saison = 'saison-3' and v.type = 'defense' group by v.joueur_id
    -- 🏰 énergie mise à défendre ses communes assiégées
    union all select 'gardien', s.defenseur, sum(s.energie_defense)::int
      from front_sieges s, d where s.cree_le >= d.debut and s.defenseur is not null and coalesce(s.energie_defense, 0) > 0 group by s.defenseur
    -- 🧱 bâtiments terminés
    union all select 'batisseur', h.joueur_id, count(distinct h.batiment_id)::int
      from batiments_historique h where h.saison = 'saison-3' and h.pret_le <= now() group by h.joueur_id
    -- 💣 bombes lancées
    union all select 'artificier', b.lanceur, count(*)::int from bombes b, d where b.lanceur is not null and b.le >= d.debut group by b.lanceur
    -- 🤲 lingots donnés au coffre de son clan
    union all select 'mecene', c.joueur_id, sum(c.lingots)::int from clan_dons c, d where c.le >= d.debut group by c.joueur_id
    -- 🤝 échanges conclus (les deux joueurs)
    union all select 'diplomate', x.jid, count(*)::int from (
        select c.proposant as jid from clan_echanges c, d where c.etat = 'accepte' and c.cree_le >= d.debut
        union all select c.destinataire from clan_echanges c, d where c.etat = 'accepte' and c.cree_le >= d.debut) x
      where x.jid is not null group by x.jid
    -- 🎯 le plus assiégé
    union all select 'cible', s.defenseur, count(*)::int
      from front_sieges s, d where s.cree_le >= d.debut and s.defenseur is not null group by s.defenseur
    -- 🃏 communes différentes dans la collection Terra
    union all select 'collectionneur', t.joueur_id, count(*)::int from terra_collection t where t.exemplaires > 0 group by t.joueur_id
    -- 📍 Communes du jour trouvées pendant la saison
    union all select 'geographe', e.joueur_id, count(distinct e.jour)::int
      from cdj_essais e, d where e.km = 0 and e.jour >= (d.debut at time zone 'Europe/Paris')::date group by e.joueur_id
    -- 📡 ⚡ 🔮 les Elo (5 duels classés au moins)
    union all select 'navigateur', r.joueur_id, r.elo from radar_joueurs r where r.parties >= 5
    union all select 'eclair', r.joueur_id, r.elo from rafale_joueurs r where r.parties >= 5
    union all select 'flair', r.joueur_id, r.elo from pom_joueurs r where r.parties >= 5
  )
  select c.badge, c.jid, c.v from chiffres c join joueurs j on j.id = c.jid
   where c.v > 0 and not est_exclu_classement(j.pseudo);
$$;

-- ---------- le podium des clans de la saison 3 (calcul de clans_classement, sans connexion) ----------
create or replace function public.clans_podium_s3()
 returns table(clan_id uuid, rang integer, nom text, tag text, points integer)
 language plpgsql stable security definer set search_path to 'public'
as $$
declare v_cap integer := coalesce(clan_cfg_n('capitale_points'), 0);
        v_depuis date := quete_jour() - 6;
begin
  return query
  with pts as materialized (
    select l.joueur_id, (coalesce(l.cartes, 0) + coalesce(l.combats, 0) + coalesce(l.territoires, 0) + coalesce(l.batiments, 0))::bigint as points
      from classement_calcul() l),
  mb as (
    select m.clan_id, m.joueur_id,
           exists (select 1 from jours_joues d where d.joueur_id = m.joueur_id and d.jour >= v_depuis) as actif,
           coalesce((select x.points from pts x where x.joueur_id = m.joueur_id), 0) as points
      from clan_membres m),
  rg as (
    select mb.*, row_number() over (partition by mb.clan_id order by mb.points desc) as r
      from mb where mb.actif),
  cl as (
    select c.id, c.nom, c.tag,
           ((select coalesce(sum(rg.points), 0) from rg where rg.clan_id = c.id and rg.r <= 5)
            + case when v_cap > 0 then v_cap * (select count(*) from capitales_clans() k where k.clan_id = c.id) else 0 end)::integer as points
      from clans c
     where (select count(*) from mb where mb.clan_id = c.id) >= 3)
  select cl.id, (row_number() over (order by cl.points desc, cl.nom))::integer, cl.nom::text, cl.tag::text, cl.points
    from cl order by cl.points desc, cl.nom limit 3;
end;
$$;

-- ---------- tout ce que la fin de saison 3 donne, sans rien écrire ----------
create or replace function public.recompenses_s3_calcul()
 returns table(cle text, joueur_id uuid, pseudo text, valeur integer, info text)
 language plpgsql security definer set search_path to 'public'
as $$
declare
  v_badges text[] := array['conquerant','rempart','gardien','batisseur','artificier','mecene','diplomate',
                           'cible','collectionneur','geographe','navigateur','eclair','flair'];
  v_pris uuid[] := '{}';
  r record;
  v_clan record;
begin
  -- 1. podium et top 10
  return query
    select case when ps.rang <= 3 then 'podium-' || ps.rang else 'top10' end, ps.joueur_id, ps.pseudo, ps.score, ps.rang::text
      from palmares_saison(exclus_classement_liste()) ps where ps.rang <= 10;

  -- 2. les clans : badge pour les membres du 1er, lauriers pour les trois premiers
  create temp table if not exists tmp_rs3_clans(clan_id uuid, rang integer, nom text, tag text, points integer) on commit drop;
  truncate tmp_rs3_clans;
  insert into tmp_rs3_clans select * from clans_podium_s3();
  select * into v_clan from tmp_rs3_clans t where t.rang = 1;
  if v_clan.clan_id is not null then
    return query
      select 'clan-champion'::text, m.joueur_id, j.pseudo, v_clan.points, v_clan.tag || ' · ' || v_clan.nom
        from clan_membres m join joueurs j on j.id = m.joueur_id
       where m.clan_id = v_clan.clan_id and m.depuis <= now() - interval '7 days';
  end if;
  return query select 'clan-trophee-' || t.rang, null::uuid, t.tag, t.points, t.clan_id::text from tmp_rs3_clans t;

  -- 3. les 13 distinctions, une par joueur (la plus nette d'abord, ex aequo tous)
  create temp table if not exists tmp_rs3(badge text, jid uuid, v integer) on commit drop;
  truncate tmp_rs3;
  insert into tmp_rs3 select * from recompenses_s3_chiffres();
  loop
    select x.badge, x.v1 into r from (
      select d.badge, max(d.v) as v1,
             (select max(d2.v) from tmp_rs3 d2 where d2.badge = d.badge and not (d2.jid = any(v_pris)) and d2.v < max(d.v)) as v2
        from tmp_rs3 d
       where d.badge = any(v_badges) and not (d.jid = any(v_pris))
       group by d.badge) x
     order by case when x.v2 is null then 1e12 else x.v1::numeric / greatest(x.v2, 1) end desc, x.v1 desc, x.badge
     limit 1;
    exit when r.badge is null;
    return query select r.badge, d.jid, j.pseudo, d.v, null::text
                   from tmp_rs3 d join joueurs j on j.id = d.jid
                  where d.badge = r.badge and d.v = r.v1 and not (d.jid = any(v_pris));
    v_pris := v_pris || array(select d.jid from tmp_rs3 d where d.badge = r.badge and d.v = r.v1 and not (d.jid = any(v_pris)));
    v_badges := array_remove(v_badges, r.badge);
  end loop;

  -- 4. seigneurs : département, canton ou province tenu à 50 % ou plus (outre-mer compris)
  return query
    with tailles as (select c.departement, count(*)::numeric n from communes c group by 1),
    parts as (select c.departement, p.joueur_id, count(*)::numeric n
                from possessions p join communes c on c.code = p.commune_code group by 1, 2)
    select 'seigneur-' || pa.departement, pa.joueur_id, j.pseudo, round(100 * pa.n / t.n)::integer, pa.departement
      from parts pa join tailles t on t.departement = pa.departement join joueurs j on j.id = pa.joueur_id
     where pa.n / t.n >= 0.5 and not est_exclu_classement(j.pseudo);

  -- 5. maîtres de région : le bonus de région du score (même calcul que front_territoires)
  return query
    with tailles as (select c.departement, count(*)::numeric n from communes c where est_zone_front(c.departement) group by 1),
    parts as (select c.departement, p.joueur_id, count(*)::numeric n
                from possessions p join communes c on c.code = p.commune_code
               where est_zone_front(c.departement) group by 1, 2),
    tetes as (select pa.departement, max(pa.n) maxi from parts pa group by 1),
    seuls as (select pa.departement, pa.joueur_id from parts pa join tetes t on t.departement = pa.departement and pa.n = t.maxi
               where (select count(*) from parts p2 where p2.departement = pa.departement and p2.n = t.maxi) = 1),
    deps as (select pa.joueur_id, pa.departement from parts pa join tailles ta on ta.departement = pa.departement
               left join seuls s on s.departement = pa.departement and s.joueur_id = pa.joueur_id
              where pa.n / ta.n >= 0.5 or (s.joueur_id is not null and pa.n / ta.n >= 0.10)),
    reg_tailles as (select cdj_region(t.departement) region, count(*) n from tailles t group by 1),
    regs as (select d.joueur_id, cdj_region(d.departement) region, count(*) n from deps d group by 1, 2)
    select 'maitre-' || translate(lower(replace(replace(rg.region, ' ', '-'), '''', '-')), 'éèêàâôîïûùçóíáúñ', 'eeeaaoiiuucoiaun'),
           rg.joueur_id, j.pseudo, rg.n::integer, rg.region
      from regs rg join reg_tailles rt on rt.region = rg.region join joueurs j on j.id = rg.joueur_id
     where rg.n * 2 > rt.n and not est_exclu_classement(j.pseudo);

  -- 6. assiégeants : une commune du Front tenue en saison 3 (tout le monde, exclus compris)
  return query
    select 'assiegeant'::text, j.id, j.pseudo, null::integer, null::text
      from joueurs j where exists (select 1 from historique h where h.joueur_id = j.id and h.saison = 'saison-3');
end;
$$;

-- ---------- attribuer (rejouable) ----------
create or replace function public.recompenses_s3_attribuer(p_confirmer boolean default false)
 returns table(etape text, valeur text)
 language plpgsql security definer set search_path to 'public'
as $$
declare
  v_badges integer := 0; v_coll integer := 0; v_paquets integer := 0; v_trophees integer := 0;
  t record;
begin
  create temp table if not exists tmp_rs3_res(cle text, joueur_id uuid, pseudo text, valeur integer, info text) on commit drop;
  truncate tmp_rs3_res;
  insert into tmp_rs3_res select * from recompenses_s3_calcul();

  if p_confirmer then
    -- les badges (tout sauf les lignes des lauriers de clan)
    insert into joueur_badges(joueur_id, badge, saison, valeur)
    select r.joueur_id, r.cle, 'saison-3', r.valeur from tmp_rs3_res r
     where r.joueur_id is not null and r.cle not like 'clan-trophee-%'
    on conflict do nothing;
    get diagnostics v_badges = row_count;
    -- la Collection Lauriers · S3 du podium : le lot, le dos et le skin
    with gagnants as (
      select r.joueur_id, case r.cle when 'podium-1' then 'or' when 'podium-2' then 'argent' else 'bronze' end as metal
        from tmp_rs3_res r where r.cle in ('podium-1', 'podium-2', 'podium-3')),
    ins as (
      insert into euros_inventaire(joueur_id, article_id)
      select g.joueur_id, p.prefixe || g.metal from gagnants g cross join (values ('pack-podium-s3-'), ('dos-podium-s3-'), ('skin-podium-s3-')) as p(prefixe)
      on conflict do nothing
      returning article_id)
    select count(*) filter (where article_id like 'pack-%') into v_coll from ins;
    -- les lauriers des trois premiers clans
    insert into clan_trophees(clan_id, saison, rang, nom, tag, moyenne)
    select c.id, 'saison-3', right(r.cle, 1)::integer, c.nom, c.tag, r.valeur
      from tmp_rs3_res r join clans c on c.id::text = r.info
     where r.cle like 'clan-trophee-%'
    on conflict do nothing;
    get diagnostics v_trophees = row_count;
    -- un paquet Terra par assiégeant, une seule fois (marque : parrainage_recompenses)
    with neufs as (
      insert into parrainage_recompenses(joueur_id, quoi, saison, paquets)
      select r.joueur_id, 'assiegeant', 'saison-3', 1 from tmp_rs3_res r where r.cle = 'assiegeant'
      on conflict do nothing
      returning joueur_id)
    update joueurs j set terra_jetons = terra_jetons_lire(j.terra_jetons, j.terra_jetons_maj) + 1, terra_jetons_maj = now()
      from neufs n where n.joueur_id = j.id;
    get diagnostics v_paquets = row_count;
  end if;

  return query select case when p_confirmer then 'ATTRIBUÉ' else 'SIMULATION' end,
                      case when p_confirmer then v_badges || ' badges, ' || v_coll || ' collections du podium, ' || v_trophees || ' lauriers de clan, ' || v_paquets || ' paquets Terra'
                           else 'rien n''a été modifié' end;
  for t in
    select r.cle, string_agg(coalesce(r.pseudo, '?') || coalesce(' (' || r.valeur || ')', ''), ', ' order by r.valeur desc nulls last, r.pseudo) as qui
      from tmp_rs3_res r where r.cle <> 'assiegeant' group by r.cle
      order by case when r.cle like 'podium-%' then 0 when r.cle = 'top10' then 1 when r.cle like 'clan-%' then 2
                    when r.cle like 'seigneur-%' then 4 when r.cle like 'maitre-%' then 5 else 3 end, r.cle
  loop
    return query select t.cle, t.qui;
  end loop;
  return query select 'assiegeant'::text, (select count(*) from tmp_rs3_res r where r.cle = 'assiegeant') || ' joueurs (1 paquet Terra chacun)';
  return query select 'contrôle : doublons', (select count(*) from (select r.joueur_id, r.cle from tmp_rs3_res r where r.joueur_id is not null group by 1, 2 having count(*) > 1) x)::text;
  return query select 'contrôle : distinctions par joueur (max)', coalesce((select max(n) from (select count(*) n from tmp_rs3_res r
                       where r.cle in ('conquerant','rempart','gardien','batisseur','artificier','mecene','diplomate','cible','collectionneur','geographe','navigateur','eclair','flair')
                       group by r.joueur_id) x), 0)::text;
end;
$$;

revoke all on function public.recompenses_s3_chiffres() from public, anon, authenticated;
revoke all on function public.clans_podium_s3() from public, anon, authenticated;
revoke all on function public.recompenses_s3_calcul() from public, anon, authenticated;
revoke all on function public.recompenses_s3_attribuer(boolean) from public, anon, authenticated;

-- ---------- les titres gagnés à la fin de la saison 3 ----------
create or replace function public.titres_possibles(p_joueur uuid)
 returns text[]
 language sql
 stable security definer
 set search_path to 'public'
as $function$
  select coalesce(array_agg(x.titre order by x.titre), '{}')
    from (select t.titre
            from (values ('parrain', 'parrain')) as t(titre, badge)
           where exists (select 1 from joueur_badges b where b.joueur_id = p_joueur and b.badge = t.badge)
          union
          -- s2-53 : les titres gagnés dans un pass de saison
          select r.valeur
            from pass_reclames c join pass_recompenses r on r.saison = c.saison and r.niveau = c.niveau and r.payant = c.payant
           where c.joueur_id = p_joueur and r.type = 'titre'
          union
          -- s2-68 : la quête d'Halloween (Terra ou Front)
          select coalesce(halloween_hantees_cfg() ->> 'titre', 'halloween-2026')
            from halloween_quete q
           where q.joueur_id = p_joueur and (q.reclame_le is not null or q.front_reclame_le is not null)
          union
          -- s3-10 : le Mess (trois couronnes à la Machine à chiffrer)
          select distinct x.gain ->> 'titre' from mess_tirages x where x.joueur_id = p_joueur and x.gain ? 'titre'
          union
          -- s3-14, s4-13 : la fin des saisons 2 et 3 (classement, seigneurs, maîtres de région)
          select case b.badge when 'podium-1' then 'champion-' || s.court when 'podium-2' then 'vice-champion-' || s.court
                              when 'podium-3' then 'troisieme-' || s.court when 'top10' then 'top10-' || s.court
                              else replace(replace(b.badge, 'seigneur-', 'seigneur-' || s.court || '-'), 'maitre-', 'maitre-' || s.court || '-') end
            from joueur_badges b
            join (values ('saison-2', 's2'), ('saison-3', 's3')) as s(saison, court) on s.saison = b.saison
           where b.joueur_id = p_joueur
             and (b.badge in ('podium-1', 'podium-2', 'podium-3', 'top10') or b.badge like 'seigneur-%' or b.badge like 'maitre-%')) x;
$function$;

-- contrôle : la simulation, rien n'est écrit
select * from public.recompenses_s3_attribuer(false);
