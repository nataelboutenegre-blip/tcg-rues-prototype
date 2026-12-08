-- s4-10 (8/12/2026) : le pass de la saison 4, « Sommets d'hiver » (3,50 €), et ce qu'il faut au serveur pour le porter.
-- Décidé par Nataël le 8/12 (19 h 14 à 19 h 30) : beaucoup de récompenses, pas de dos seul (toujours la collection),
-- une saison d'au moins 4 semaines. FERMÉ : pass_saisons.debut reste vide et l'article pass-s4 est inactif.
-- Ouverture le jour J : _sql/s4-11-pass-ouverture.sql.
--
-- Ce qui change pour tous les pass :
--   - DEUX récompenses par niveau (une gratuite, une du pass) : la clé devient (saison, niveau, payant)
--   - le niveau 0 du pass : réclamable dès l'achat
--   - types nouveaux : 'collection' (un skin et son dos), 'choix' (une collection en vente, au choix du joueur)
--   - un objet déjà possédé est remplacé par des TerraPoints (150)
--   - pass_etat(p_saison) : un modérateur peut regarder un pass pas encore ouvert
-- Le jeu en ligne (pass de la saison 3) continue d'appeler pass_reclamer(p_niveau) : toujours accepté.

-- ---------- 1. les tables ----------
alter table public.pass_recompenses drop constraint pass_recompenses_pkey, add primary key (saison, niveau, payant);
alter table public.pass_recompenses drop constraint pass_recompenses_type_check,
  add constraint pass_recompenses_type_check check (type = any (array['tp', 'energie', 'titre', 'dos', 'habillage', 'skin', 'paquet', 'lingots', 'atelier', 'collection', 'choix']));
alter table public.pass_reclames add column if not exists payant boolean not null default false, add column if not exists choix text;
update public.pass_reclames c set payant = r.payant
  from public.pass_recompenses r where r.saison = c.saison and r.niveau = c.niveau and c.payant is distinct from r.payant;
alter table public.pass_reclames drop constraint pass_reclames_pkey, add primary key (joueur_id, saison, niveau, payant);

-- ---------- 2. l'état du pass ----------
drop function if exists public.pass_etat();
create or replace function public.pass_etat(p_saison text default null)
 returns jsonb language plpgsql stable security definer set search_path to 'public'
as $function$
declare
  v_uid uuid := auth.uid();
  p pass_saisons%rowtype;
  v_xp integer; v_niv integer; v_q integer; v_a integer; v_possede boolean;
  v_apercu boolean := false; v_bonus integer := 0;
begin
  if v_uid is null then raise exception 'Non connecte'; end if;
  if p_saison is not null and discussion_est_moderateur(v_uid) then   -- s4-10 : le modérateur regarde un pass avant son ouverture
    select s.* into p from pass_saisons s where s.saison = p_saison;
    v_apercu := p.saison is not null and (p.debut is null or p.debut > now());
  end if;
  if p.saison is null then select * into p from pass_recent(); end if;
  if p.saison is null and discussion_est_moderateur(v_uid) then
    select s.* into p from pass_saisons s where s.debut is null and s.fin > now() order by s.fin desc limit 1;
    v_apercu := p.saison is not null;
  end if;
  if p.saison is null then return jsonb_build_object('actif', false); end if;
  select coalesce(sum(x.quetes + x.actions), 0) into v_xp from pass_xp x where x.joueur_id = v_uid and x.saison = p.saison;
  select coalesce(sum(x.quetes), 0), coalesce(sum(x.actions), 0) into v_q, v_a
    from pass_xp x where x.joueur_id = v_uid and x.saison = p.saison and x.jour = quete_jour();
  v_niv := least(p.niveaux, v_xp / p.xp_niveau);
  v_possede := exists(select 1 from euros_inventaire i where i.joueur_id = v_uid and i.article_id = p.article_id);
  if coalesce(p.bonus_xp, 0) > 0 and coalesce(p.bonus_tp, 0) > 0 then
    v_bonus := greatest(0, (v_xp - p.niveaux * p.xp_niveau) / p.bonus_xp
                 - coalesce((select b.n from pass_bonus b where b.joueur_id = v_uid and b.saison = p.saison), 0));
  end if;
  return jsonb_build_object(
    'actif', now() < p.fin, 'saison', p.saison, 'nom', p.nom, 'debut', p.debut, 'fin', p.fin,
    'niveaux', p.niveaux, 'xp_niveau', p.xp_niveau, 'xp', v_xp, 'niveau', v_niv,
    'dans_niveau', case when v_niv >= p.niveaux then p.xp_niveau else v_xp - v_niv * p.xp_niveau end,
    'jour_quetes', v_q, 'jour_actions', v_a, 'xp_quete', p.xp_quete, 'plafond_actions', p.plafond_actions,
    'possede', v_possede, 'article', p.article_id,
    'prix', (select a.prix_centimes from euros_articles a where a.id = p.article_id),
    'en_vente', coalesce((select a.actif from euros_articles a where a.id = p.article_id), false),
    'recompenses', (select jsonb_agg(jsonb_build_object(
        'niveau', r.niveau, 'payant', r.payant, 'type', r.type, 'valeur', r.valeur, 'quantite', r.quantite,
        'nom', r.nom, 'dispo', r.dispo,
        'contenu', case when r.type = 'collection' then (select to_jsonb(a.contenu) from euros_articles a where a.id = r.valeur) end,
        'recu', c.joueur_id is not null, 'choix', c.choix)
        order by r.niveau, r.payant)
      from pass_recompenses r
      left join pass_reclames c on c.joueur_id = v_uid and c.saison = r.saison and c.niveau = r.niveau and c.payant = r.payant
     where r.saison = p.saison),
    -- s4-10 : les collections que le joueur peut choisir (en vente, pas encore à lui)
    'choix_possibles', (select coalesce(jsonb_agg(jsonb_build_object('id', a.id, 'nom', a.nom, 'contenu', to_jsonb(a.contenu)) order by a.ordre), '[]'::jsonb)
       from euros_articles a
      where a.type = 'collection' and a.actif
        and exists (select 1 from unnest(a.contenu) x where not exists (select 1 from euros_inventaire i where i.joueur_id = v_uid and i.article_id = x))))
    || jsonb_build_object('bonus_xp', coalesce(p.bonus_xp, 0), 'bonus_tp', coalesce(p.bonus_tp, 0), 'bonus_dus', v_bonus, 'apercu', v_apercu);
end;
$function$;
grant execute on function public.pass_etat(text) to authenticated;

-- ---------- 3. réclamer ----------
drop function if exists public.pass_reclamer(integer);
create or replace function public.pass_reclamer(p_niveau integer default null, p_payant boolean default null, p_choix text default null)
 returns jsonb language plpgsql security definer set search_path to 'public'
as $function$
declare
  v_uid uuid := auth.uid();
  p pass_saisons%rowtype;
  r pass_recompenses%rowtype;
  a euros_articles%rowtype;
  v_niv integer; v_possede boolean; v numeric; n integer := 0;
  l numeric; l2 numeric; v_donne integer; v_repli integer := 0;
  v_precis boolean;        -- une récompense précise est demandée : on dit pourquoi elle est refusée
  v_choix text; v_deja boolean;
  c_repli constant integer := 150;   -- un objet déjà possédé devient des TerraPoints
begin
  if v_uid is null then raise exception 'Non connecte'; end if;
  select * into p from pass_recent();
  if p.saison is null then raise exception 'Pas de pass en cours'; end if;
  perform 1 from joueurs where id = v_uid for update;
  select least(p.niveaux, coalesce(sum(x.quetes + x.actions), 0)::integer / p.xp_niveau) into v_niv
    from pass_xp x where x.joueur_id = v_uid and x.saison = p.saison;
  v_possede := exists(select 1 from euros_inventaire i where i.joueur_id = v_uid and i.article_id = p.article_id);
  v_precis := p_niveau is not null and (p_payant is not null
              or (select count(*) from pass_recompenses rr where rr.saison = p.saison and rr.niveau = p_niveau) = 1);

  for r in select * from pass_recompenses rr where rr.saison = p.saison
            and (p_niveau is null or rr.niveau = p_niveau) and (p_payant is null or rr.payant = p_payant)
            order by rr.niveau, rr.payant loop
    if r.type = 'paquet' then   -- un paquet s'ouvre avec pass_ouvrir_paquet
      if v_precis then raise exception 'Ce paquet s''ouvre depuis le pass'; end if;
      continue;
    end if;
    if r.type = 'choix' and p_choix is null then   -- une collection au choix : il faut dire laquelle
      if v_precis then raise exception 'Choisis une collection'; end if;
      continue;
    end if;
    if v_precis then
      if r.niveau > v_niv then raise exception 'Niveau pas encore atteint'; end if;
      if r.payant and not v_possede then raise exception 'Cette récompense est dans le pass'; end if;
      if not r.dispo then raise exception 'Cette récompense arrive bientôt'; end if;
      if exists(select 1 from pass_reclames c where c.joueur_id = v_uid and c.saison = p.saison and c.niveau = r.niveau and c.payant = r.payant) then
        raise exception 'Récompense déjà récupérée';
      end if;
    else
      continue when r.niveau > v_niv or (r.payant and not v_possede) or not r.dispo
                 or exists(select 1 from pass_reclames c where c.joueur_id = v_uid and c.saison = p.saison and c.niveau = r.niveau and c.payant = r.payant);
    end if;

    v_choix := null;
    if r.type = 'tp' then
      perform set_config('terrafront.motif', 'pass', true);
      update joueurs set solde = coalesce(solde, 0) + r.quantite where id = v_uid;
    elsif r.type = 'energie' then
      select front_energie_lire(j.front_energie, j.front_energie_maj) into v from joueurs j where j.id = v_uid;
      update joueurs set front_energie = least(front_energie_reglage('plafond'), v + r.quantite), front_energie_maj = now() where id = v_uid;
    elsif r.type = 'lingots' then   -- jusqu'au plafond de la réserve, le reste en TP (taux du Mess)
      l := lingots_figer(v_uid);
      l2 := greatest(l, least(lingots_max(v_uid), l + r.quantite));
      v_donne := greatest(0, floor(l2) - floor(l))::integer;
      update joueurs set lingots = l2 where id = v_uid;
      if v_donne < r.quantite then
        v_repli := v_repli + (r.quantite - v_donne) * coalesce((mess_cfg() -> 'ration' ->> 'tp_par_lingot')::integer, 15);
      end if;
    elsif r.type in ('dos', 'habillage', 'skin', 'atelier') then
      if exists (select 1 from euros_inventaire i where i.joueur_id = v_uid and i.article_id = r.valeur) then v_repli := v_repli + c_repli; end if;
      insert into euros_inventaire(joueur_id, article_id) values (v_uid, r.valeur) on conflict do nothing;
    elsif r.type in ('collection', 'choix') then   -- s4-10 : le skin et son dos, ensemble
      if r.type = 'choix' and p_choix = 'tp' then
        -- plus aucune collection à choisir : des TerraPoints à la place
        if exists (select 1 from euros_articles x where x.type = 'collection' and x.actif
                    and exists (select 1 from unnest(x.contenu) y where not exists (select 1 from euros_inventaire i where i.joueur_id = v_uid and i.article_id = y))) then
          raise exception 'Il te reste des collections à choisir';
        end if;
        v_repli := v_repli + 2 * c_repli; v_choix := 'tp';
      else
        select * into a from euros_articles x
         where x.id = case when r.type = 'choix' then p_choix else r.valeur end and x.type = 'collection'
           and (r.type = 'collection' or x.actif);
        if a.id is null then raise exception 'Collection inconnue'; end if;
        v_deja := not exists (select 1 from unnest(a.contenu) y where not exists (select 1 from euros_inventaire i where i.joueur_id = v_uid and i.article_id = y));
        if v_deja and r.type = 'choix' then raise exception 'Tu as déjà cette collection'; end if;
        if v_deja then v_repli := v_repli + c_repli; end if;
        insert into euros_inventaire(joueur_id, article_id) select v_uid, y from unnest(array[a.id] || a.contenu) y on conflict do nothing;
        v_choix := case when r.type = 'choix' then a.id end;
      end if;
    end if;   -- un titre : rien à faire, titres_possibles lit pass_reclames
    insert into pass_reclames(joueur_id, saison, niveau, payant, choix) values (v_uid, p.saison, r.niveau, r.payant, v_choix);
    n := n + 1;
  end loop;
  if v_repli > 0 then
    perform set_config('terrafront.motif', 'pass', true);
    update joueurs set solde = coalesce(solde, 0) + v_repli where id = v_uid;
  end if;
  if p_niveau is null and n = 0 then raise exception 'Rien à réclamer pour l''instant'; end if;
  return pass_etat() || jsonb_build_object('reclamees', n, 'tp_repli', v_repli);
end;
$function$;
grant execute on function public.pass_reclamer(integer, boolean, text) to authenticated;

-- ---------- 4. les paquets et les titres suivent la nouvelle clé ----------
create or replace function pg_temp.retouche(f text, a text, b text) returns void language plpgsql as $r$
declare d text;
begin
  select pg_get_functiondef(p.oid) into d from pg_proc p where p.proname = f and p.pronamespace = 'public'::regnamespace;
  if d is null then raise exception 'retouche % : fonction introuvable', f; end if;
  if position(b in d) > 0 then return; end if;
  if position(a in d) = 0 then raise exception 'retouche % : repère introuvable (%)', f, left(a, 70); end if;
  execute replace(d, a, b);
end $r$;
select pg_temp.retouche('pass_ouvrir_paquet',
  'select * into r from pass_recompenses rr where rr.saison = p.saison and rr.niveau = p_niveau;',
  'select * into r from pass_recompenses rr where rr.saison = p.saison and rr.niveau = p_niveau and rr.type = ''paquet'' order by rr.payant limit 1;   -- s4-10');
select pg_temp.retouche('pass_ouvrir_paquet',
  'if exists(select 1 from pass_reclames c where c.joueur_id = v_uid and c.saison = p.saison and c.niveau = r.niveau) then',
  'if exists(select 1 from pass_reclames c where c.joueur_id = v_uid and c.saison = p.saison and c.niveau = r.niveau and c.payant = r.payant) then');
select pg_temp.retouche('pass_ouvrir_paquet',
  'insert into pass_reclames(joueur_id, saison, niveau) values (v_uid, p.saison, r.niveau);',
  'insert into pass_reclames(joueur_id, saison, niveau, payant) values (v_uid, p.saison, r.niveau, r.payant);');
select pg_temp.retouche('titres_possibles',
  'from pass_reclames c join pass_recompenses r on r.saison = c.saison and r.niveau = c.niveau',
  'from pass_reclames c join pass_recompenses r on r.saison = c.saison and r.niveau = c.niveau and r.payant = c.payant');

-- ---------- 5. les objets exclusifs de la saison 4 (jamais en vente : actif = false) ----------
insert into public.euros_articles (id, type, nom, description, prix_centimes, reserve_og, saison, actif, ordre, contenu) values
  ('skin-cimes',     'skin',       'Skin Cimes',        'Pass Sommets d''hiver',                         299, false, null, false, 296, null),
  ('dos-cimes',      'dos',        'Dos Cimes',         'Pass Sommets d''hiver',                         299, false, null, false, 196, null),
  ('pack-cimes',     'collection', 'Collection Cimes',  'Le dos et le skin Cimes · pass Sommets d''hiver', 350, false, null, false, 286, array['dos-cimes', 'skin-cimes']),
  ('skin-blizzard',  'skin',       'Skin Blizzard',     'Pass Sommets d''hiver, niveau 20',              299, false, null, false, 297, null),
  ('dos-blizzard',   'dos',        'Dos Blizzard',      'Pass Sommets d''hiver, niveau 20',              299, false, null, false, 197, null),
  ('pack-blizzard',  'collection', 'Collection Blizzard', 'Le dos et le skin Blizzard · pass Sommets d''hiver', 350, false, null, false, 287, array['dos-blizzard', 'skin-blizzard']),
  ('paquet-glacier', 'habillage',  'Paquet Glacier',    'Pass Sommets d''hiver, niveau 3',               299, false, null, false, 58, null),
  ('paquet-cadeau',  'habillage',  'Paquet Cadeau',     'Pass Sommets d''hiver, niveau 12',              299, false, null, false, 59, null),
  ('atelier-givre',  'effet',      'Finition Givre d''argent', 'Pass Sommets d''hiver, niveau 16',       299, false, null, false, 451, null)
on conflict (id) do nothing;
insert into public.euros_articles (id, type, nom, description, prix_centimes, reserve_og, saison, actif, ordre, contenu)
select 'pass-s4', 'pass', 'Pass Sommets d''hiver', a.description, 350, false, 'saison-4', false, a.ordre, null
  from public.euros_articles a where a.id = 'pass-s3'
on conflict (id) do nothing;

-- ---------- 6. le pass « Sommets d'hiver » : 13/12/2026 → 10/01/2027 (4 semaines), 20 niveaux de 1 000 XP ----------
insert into public.pass_saisons (saison, nom, article_id, debut, fin, niveaux, xp_niveau, xp_quete, plafond_actions, bonus_xp, bonus_tp)
values ('saison-4', 'Sommets d''hiver', 'pass-s4', null, '2027-01-10 09:00:00+00', 20, 1000, 100, 500, 1000, 100)
on conflict (saison) do nothing;

delete from public.pass_recompenses where saison = 'saison-4';
insert into public.pass_recompenses (saison, niveau, payant, type, valeur, quantite, nom, dispo) values
  -- la piste gratuite
  ('saison-4',  1, false, 'tp',      null,                 100, '100 TerraPoints', true),
  ('saison-4',  2, false, 'energie', null,                  10, '+10 énergie', true),
  ('saison-4',  3, false, 'lingots', null,                   5, '5 lingots', true),
  ('saison-4',  4, false, 'titre',   'pass-s4-recrue',       0, 'Titre « Recrue des neiges »', true),
  ('saison-4',  5, false, 'paquet',  'paquet-garanti',       1, 'Paquet garanti', true),
  ('saison-4',  6, false, 'tp',      null,                 150, '150 TerraPoints', true),
  ('saison-4',  7, false, 'energie', null,                  15, '+15 énergie', true),
  ('saison-4',  8, false, 'lingots', null,                   5, '5 lingots', true),
  ('saison-4',  9, false, 'tp',      null,                 200, '200 TerraPoints', true),
  ('saison-4', 10, false, 'paquet',  'paquet-departement',   1, 'Paquet du département', true),
  ('saison-4', 11, false, 'tp',      null,                 200, '200 TerraPoints', true),
  ('saison-4', 12, false, 'energie', null,                  15, '+15 énergie', true),
  ('saison-4', 13, false, 'lingots', null,                  10, '10 lingots', true),
  ('saison-4', 14, false, 'titre',   'pass-s4-montagnard',   0, 'Titre « Montagnard »', true),
  ('saison-4', 15, false, 'paquet',  'paquet-garanti',       1, 'Paquet garanti', true),
  ('saison-4', 16, false, 'tp',      null,                 250, '250 TerraPoints', true),
  ('saison-4', 17, false, 'energie', null,                  20, '+20 énergie', true),
  ('saison-4', 18, false, 'lingots', null,                  10, '10 lingots', true),
  ('saison-4', 19, false, 'paquet',  'paquet-garanti',       1, 'Paquet garanti', true),
  ('saison-4', 20, false, 'titre',   'pass-s4-veteran',      0, 'Titre « Vétéran de la saison 4 »', true),
  -- la piste du pass (dispo = false : le dessin n'est pas encore dans le jeu)
  ('saison-4',  0, true, 'collection', 'pack-cimes',         0, 'Collection Cimes', false),
  ('saison-4',  1, true, 'titre',     'pass-s4-pionnier',    0, 'Titre « Pionnier de la saison 4 »', true),
  ('saison-4',  2, true, 'habillage', 'paquet-kraft',        0, 'Paquet Kraft', true),
  ('saison-4',  3, true, 'habillage', 'paquet-glacier',      0, 'Paquet Glacier', false),
  ('saison-4',  4, true, 'atelier',   'atelier-etoiles',     0, 'Halo Étoiles', true),
  ('saison-4',  5, true, 'titre',     'pass-s4-eclaireur',   0, 'Titre « Éclaireur des cimes »', true),
  ('saison-4',  6, true, 'habillage', 'paquet-neon',         0, 'Paquet Néon', true),
  ('saison-4',  7, true, 'atelier',   'atelier-doree',       0, 'Bordure Dorée', true),
  ('saison-4',  8, true, 'atelier',   'atelier-chrome',      0, 'Finition Chrome', true),
  ('saison-4',  9, true, 'titre',     'pass-s4-col',         0, 'Titre « Gardien du col »', true),
  ('saison-4', 10, true, 'choix',     null,                  0, 'Une collection au choix', true),
  ('saison-4', 11, true, 'habillage', 'paquet-comete',       0, 'Paquet Comète', true),
  ('saison-4', 12, true, 'habillage', 'paquet-cadeau',       0, 'Paquet Cadeau', false),
  ('saison-4', 13, true, 'atelier',   'atelier-cristal',     0, 'Finition Cristal', true),
  ('saison-4', 14, true, 'titre',     'pass-s4-neiges',      0, 'Titre « Seigneur des neiges »', true),
  ('saison-4', 15, true, 'atelier',   'atelier-braises',     0, 'Halo Braises', true),
  ('saison-4', 16, true, 'atelier',   'atelier-givre',       0, 'Finition Givre d''argent', false),
  ('saison-4', 17, true, 'habillage', 'paquet-maree',        0, 'Paquet Marée', true),
  ('saison-4', 18, true, 'choix',     null,                  0, 'Une 2e collection au choix', true),
  ('saison-4', 19, true, 'titre',     'pass-s4-sommets',     0, 'Titre « Maître des sommets »', true),
  ('saison-4', 20, true, 'collection', 'pack-blizzard',      0, 'Collection Blizzard', false);
