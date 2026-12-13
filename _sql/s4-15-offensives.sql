-- s4-15 : les offensives (fiche : claude/idee-fronts.md, validée par Nataël le 13/12/2026).
-- Une offensive = une file de 2 à 5 communes d'un même joueur, attaquées l'une après l'autre, et AUTANT de communes de
-- l'attaquant mises en jeu (« tu mises autant que tu vises »). La jauge va dans les deux sens : quand le défenseur vide
-- la jauge de la commune de tête, son surplus part en contre-offensive sur la première commune mise en jeu.
-- Les deux sens sont de VRAIS sièges (front_sieges) : toutes les règles du siège s'appliquent sans exception.
-- L'offensive ne fait que les relier (colonne offensive_id) et faire suivre l'énergie.
--
-- Interrupteur : config_jeu 'offensives' → actif 0 (éteint). Tant qu'aucun siège n'a d'offensive_id, les six retouches
-- des fonctions du siège (tout en bas) ne changent rien.
-- Rejouable. À lancer seulement après le « ok » de Nataël.

begin;

insert into public.config_jeu (cle, valeur)
values ('offensives', '{"actif": 0, "testeurs": [], "max": 5, "elan": 0.05, "elan_max": 0.2, "base_km": 20, "contact_km": 30}')
on conflict (cle) do nothing;

create table if not exists public.front_offensives (
  id bigint generated always as identity primary key,
  attaquant uuid not null,
  defenseur uuid not null,
  cibles text[] not null,                 -- les communes visées, dans l'ordre
  mises text[] not null,                  -- les communes de l'attaquant mises en jeu, dans l'ordre
  prises integer not null default 0,      -- cibles prises par l'attaquant (son élan)
  perdues integer not null default 0,     -- mises prises par le défenseur (son élan)
  rang integer not null default 1,        -- la cible en cours
  rang_mise integer not null default 1,   -- la mise en cours
  cree_le timestamptz not null default now(),
  fini_le timestamptz,
  resultat text);
create unique index if not exists front_offensives_une on public.front_offensives (attaquant) where fini_le is null;
create index if not exists front_offensives_defenseur on public.front_offensives (defenseur) where fini_le is null;
alter table public.front_offensives enable row level security;   -- aucune règle : on ne la lit que par les fonctions

alter table public.front_sieges add column if not exists offensive_id bigint references public.front_offensives (id);
create index if not exists front_sieges_offensive on public.front_sieges (offensive_id) where offensive_id is not null;

-- ---------- réglages ----------
create or replace function public.offensive_n(p_cle text, p_defaut numeric) returns numeric
language sql stable security definer set search_path to 'public' as $f$
  select coalesce((select (valeur::jsonb ->> p_cle)::numeric from config_jeu where cle = 'offensives'), p_defaut) $f$;

create or replace function public.offensives_ouvertes(p_uid uuid) returns boolean
language sql stable security definer set search_path to 'public' as $f$
  select coalesce((select coalesce((valeur::jsonb ->> 'actif')::numeric, 0) >= 1 or coalesce(valeur::jsonb -> 'testeurs', '[]'::jsonb) ? p_uid::text
                     from config_jeu where cle = 'offensives'), false) $f$;

-- ni légendaire ni capitale : elles restent des sièges à part
create or replace function public.offensive_interdite(p_code text, p_tier text) returns boolean
language sql immutable as $f$
  select p_tier = 'legendaire' or p_code like '751__'
      or p_code in ('ES28079', 'CH351', 'BE21004', 'LU0304', 'IT058091', 'DE11000000', 'NL0363', 'PT1106') $f$;

-- l'élan : +5 % par commune déjà prise dans cette offensive (au plus +20 %), pour celui qui pousse
create or replace function public.offensive_elan(p_uid uuid, p_code text) returns numeric
language sql stable security definer set search_path to 'public' as $f$
  select coalesce((select 1 + least(offensive_n('elan_max', 0.2), offensive_n('elan', 0.05) * case when f.attaquant = o.attaquant then o.prises else o.perdues end)
                     from front_sieges f join front_offensives o on o.id = f.offensive_id
                    where f.attaquant = p_uid and f.commune_code = p_code and f.fini_le is null and o.fini_le is null limit 1), 1) $f$;

-- les communes mises en jeu : les plus proches de la première cible, à 20 km au plus ; ni légendaire, ni capitale, ni gardée ★, ni sous bouclier
create or replace function public.offensive_mises(p_uid uuid, p_cible text, p_n integer) returns text[]
language sql stable security definer set search_path to 'public' as $f$
  select coalesce(array_agg(t.code order by t.d, t.code), '{}')
    from (select k.code, dist_km(k.latitude, k.longitude, c.latitude, c.longitude) as d
            from communes c
            join possessions p on p.joueur_id = p_uid
            join communes k on k.code = p.commune_code
           where c.code = p_cible and k.code <> p_cible
             and not offensive_interdite(k.code, k.tier) and not coalesce(p.gardee, false)
             and (p.bouclier_jusqua is null or p.bouclier_jusqua <= now())
             and k.latitude between c.latitude - 0.5 and c.latitude + 0.5 and k.longitude between c.longitude - 0.8 and c.longitude + 0.8
             and dist_km(k.latitude, k.longitude, c.latitude, c.longitude) <= offensive_n('base_km', 20)
           order by 2, 1 limit p_n) t $f$;

-- pourquoi cette offensive ne peut pas partir (null : elle peut)
create or replace function public.offensive_refus(p_uid uuid, p_codes text[]) returns text
language plpgsql stable security definer set search_path to 'public' as $f$
declare v_n integer := coalesce(array_length(p_codes, 1), 0); v_max integer := offensive_n('max', 5)::integer; i integer;
  c communes; po possessions; v_def uuid; v_min numeric; v_mises integer;
begin
  if not offensives_ouvertes(p_uid) or not siege_actif() then return 'Les offensives ne sont pas encore ouvertes'; end if;
  if siege_nuit_mode() = 'ferme' then return 'Le Front dort entre 0 h et 7 h : reviens à 7 h'; end if;
  if v_n < 2 then return 'Choisis au moins 2 communes qui se touchent'; end if;
  if v_n > v_max then return 'Au plus ' || v_max || ' communes par offensive'; end if;
  if (select count(distinct x) from unnest(p_codes) x) <> v_n then return 'La même commune est choisie deux fois'; end if;
  if exists (select 1 from front_offensives where attaquant = p_uid and fini_le is null) then return 'Tu as déjà une offensive en cours'; end if;
  for i in 1..v_n loop
    select * into c from communes where code = p_codes[i];
    if c.code is null then return 'Commune inconnue'; end if;
    select * into po from possessions where commune_code = c.code;
    if po.joueur_id is null then return c.nom || ' n''appartient à personne'; end if;
    if po.joueur_id = p_uid then return c.nom || ' est à toi'; end if;
    if i = 1 then v_def := po.joueur_id;
      if meme_clan(p_uid, v_def) then return 'Tu ne peux pas attaquer un membre de ton clan'; end if;
      if siege_doit_etre_long(c.code, c.tier, v_def, false) and siege_longs_en_cours(p_uid) >= siege_places(p_uid) then
        return 'Tes ' || siege_places(p_uid) || ' places de sièges longs sont prises : finis-en un ou abandonne-le'; end if;
    elsif po.joueur_id <> v_def then return 'Une offensive vise un seul joueur : ' || c.nom || ' est à quelqu''un d''autre'; end if;
    if po.acquired_at > now() - make_interval(hours => siege_n('immunite_h')::int) then
      return c.nom || ' vient de changer de main : elle est protégée ' || siege_n('immunite_h')::int || ' h'; end if;
    if offensive_interdite(c.code, c.tier) then return c.nom || ' est une légendaire ou une capitale : assiège-la à part'; end if;
    if po.bouclier_jusqua is not null and po.bouclier_jusqua > now() then return c.nom || ' est protégée par un bouclier'; end if;
    if exists (select 1 from front_sieges where attaquant = p_uid and commune_code = c.code and fini_le is null) then
      return 'Tu assièges déjà ' || c.nom || ' : finis ce siège ou abandonne-le'; end if;
    if i > 1 then   -- garde-fou : le jeu vérifie qu'elles se touchent, ici on refuse seulement les communes loin des autres
      select min(dist_km(k.latitude, k.longitude, c.latitude, c.longitude)) into v_min from communes k where k.code = any (p_codes[1:i - 1]);
      if v_min is null or v_min > offensive_n('contact_km', 30) then return c.nom || ' ne touche pas les autres communes'; end if;
    end if;
  end loop;
  v_mises := coalesce(array_length(offensive_mises(p_uid, p_codes[1], v_n), 1), 0);
  if v_mises < v_n then
    return 'Tu mises autant que tu vises : il te faut ' || v_n || ' communes à moins de ' || offensive_n('base_km', 20)::int || ' km de '
        || (select nom from communes where code = p_codes[1]) || ' (tu en as ' || v_mises || ')'; end if;
  return null;
end $f$;

-- ---------- la fin ----------
create or replace function public.offensive_finir(p_o bigint, p_resultat text) returns void
language plpgsql security definer set search_path to 'public' as $f$
declare o front_offensives; r record; v_a text; v_d text;
begin
  select * into o from front_offensives where id = p_o and fini_le is null for update;
  if o.id is null then return; end if;
  update front_offensives set fini_le = now(), resultat = p_resultat where id = p_o;   -- d'abord : les fermetures ci-dessous ne rappellent plus l'offensive
  for r in select id, attaquant from front_sieges where offensive_id = p_o and fini_le is null loop
    perform siege_fermer(r.id, case when p_resultat = 'dissoute' and r.attaquant = o.attaquant then 'abandon' else 'fin_offensive' end);
  end loop;
  select pseudo into v_a from joueurs where id = o.attaquant; select pseudo into v_d from joueurs where id = o.defenseur;
  select prises, perdues into o.prises, o.perdues from front_offensives where id = p_o;
  perform notifier_joueur(o.attaquant, case p_resultat when 'victoire' then '⚔️ Offensive réussie' when 'retournee' then '💥 Ton offensive s''est retournée contre toi' else '⚔️ Ton offensive est terminée' end,
    o.prises || ' commune' || case when o.prises > 1 then 's' else '' end || ' prise' || case when o.prises > 1 then 's' else '' end || ' à ' || coalesce(v_d, 'ton adversaire')
    || case when o.perdues > 0 then ' · ' || o.perdues || ' perdue' || case when o.perdues > 1 then 's' else '' end else '' end, './?onglet=combat', 'offensive-fin-' || p_o);
  perform notifier_joueur(o.defenseur, case p_resultat when 'retournee' then '🛡️ Offensive retournée !' else '🛡️ L''offensive de ' || coalesce(v_a, 'ton adversaire') || ' est terminée' end,
    o.perdues || ' commune' || case when o.perdues > 1 then 's' else '' end || ' gagnée' || case when o.perdues > 1 then 's' else '' end
    || ' · ' || o.prises || ' perdue' || case when o.prises > 1 then 's' else '' end, './?onglet=defense', 'offensive-fin-' || p_o);
end $f$;

-- ---------- ouvrir le siège de la cible suivante (l'énergie qui attendait suit) ----------
create or replace function public.offensive_ouvrir_tete(p_o bigint, p_attente integer default 0) returns bigint
language plpgsql security definer set search_path to 'public' as $f$
declare o front_offensives; po possessions; v_code text; v_tier text; v_id bigint; v_reste integer; v_n integer;
begin
  select * into o from front_offensives where id = p_o and fini_le is null for update;
  if o.id is null then return null; end if;
  v_n := array_length(o.cibles, 1);
  loop
    if o.rang > v_n then   -- plus rien à prendre
      perform siege_rendre_energie(o.attaquant, p_attente);
      perform offensive_finir(p_o, case when o.prises > 0 then 'victoire' else 'sans_cible' end);
      return null;
    end if;
    v_code := o.cibles[o.rang];
    select * into po from possessions where commune_code = v_code;
    exit when po.joueur_id = o.defenseur and (po.bouclier_jusqua is null or po.bouclier_jusqua <= now());
    o.rang := o.rang + 1;   -- elle n'est plus à prendre (elle a changé de main, bouclier) : on la saute
  end loop;
  update front_offensives set rang = o.rang where id = p_o;
  select tier into v_tier from communes where code = v_code;
  select id into v_id from front_sieges where attaquant = o.attaquant and commune_code = v_code and fini_le is null for update;
  if v_id is null then
    insert into front_sieges (attaquant, commune_code, defenseur, tier, offensive_id) values (o.attaquant, v_code, o.defenseur, v_tier, p_o) returning id into v_id;
  else
    update front_sieges set offensive_id = p_o, derniere_vague = now() where id = v_id;
  end if;
  if coalesce(p_attente, 0) > 0 then
    v_reste := siege_appliquer(v_id, p_attente);
    update front_sieges set attente = attente + v_reste where id = v_id and fini_le is null;
  end if;
  return v_id;
end $f$;

-- ---------- la contre-offensive : le siège du défenseur sur la commune mise en jeu ----------
create or replace function public.offensive_ouvrir_contre(p_o bigint, p_energie integer) returns bigint
language plpgsql security definer set search_path to 'public' as $f$
declare o front_offensives; po possessions; v_code text; v_tier text; v_nom text; v_id bigint; v_reste integer; v_n integer; v_neuf boolean := false;
begin
  select * into o from front_offensives where id = p_o and fini_le is null for update;
  if o.id is null then return null; end if;
  select id into v_id from front_sieges where offensive_id = p_o and attaquant = o.defenseur and fini_le is null for update;
  if v_id is null then
    v_n := array_length(o.mises, 1);
    loop
      if o.rang_mise > v_n then   -- plus rien en jeu
        perform siege_rendre_energie(o.defenseur, p_energie);
        perform offensive_finir(p_o, case when o.perdues > 0 then 'retournee' else 'repoussee' end);
        return null;
      end if;
      v_code := o.mises[o.rang_mise];
      select * into po from possessions where commune_code = v_code;
      exit when po.joueur_id = o.attaquant;   -- un bouclier ne protège pas une commune mise en jeu : pas de fuite
      o.rang_mise := o.rang_mise + 1;
    end loop;
    update front_offensives set rang_mise = o.rang_mise where id = p_o;
    select tier, nom into v_tier, v_nom from communes where code = v_code;
    select id into v_id from front_sieges where attaquant = o.defenseur and commune_code = v_code and fini_le is null for update;
    if v_id is null then
      insert into front_sieges (attaquant, commune_code, defenseur, tier, offensive_id) values (o.defenseur, v_code, o.attaquant, v_tier, p_o) returning id into v_id;
      v_neuf := true;
    else
      update front_sieges set offensive_id = p_o where id = v_id;
    end if;
    perform notifier_joueur(o.attaquant, '💥 Contre-offensive sur ' || v_nom,
      coalesce((select pseudo from joueurs where id = o.defenseur), 'Le défenseur') || ' a vidé ta jauge et pousse sur ta commune. Envoie une vague pour le repousser.',
      './?onglet=combat', 'contre-' || p_o || '-' || o.rang_mise);
  end if;
  if coalesce(p_energie, 0) > 0 then
    update front_sieges set energie_mise = energie_mise + p_energie, derniere_vague = now() where id = v_id;
    v_reste := siege_appliquer(v_id, p_energie);
    update front_sieges set attente = attente + v_reste where id = v_id and fini_le is null;
  end if;
  return v_id;
end $f$;

-- ---------- le surplus d'un renfort (appelé par siege_renforcer quand la jauge est vidée) ----------
create or replace function public.offensive_surplus(p_siege bigint, p_n integer) returns void
language plpgsql security definer set search_path to 'public' as $f$
declare s front_sieges; o front_offensives; v_abs integer; v_tete bigint; v_reste integer;
begin
  if coalesce(p_n, 0) <= 0 then return; end if;
  select * into s from front_sieges where id = p_siege for update;
  select * into o from front_offensives where id = s.offensive_id and fini_le is null for update;
  if o.id is null then return; end if;
  if s.attaquant = o.attaquant then
    -- la jauge de tête est vide : la réserve de l'attaquant encaisse d'abord (1 pour 1), le reste part en contre-offensive
    v_abs := least(coalesce(s.attente, 0), p_n);
    if v_abs > 0 then update front_sieges set attente = attente - v_abs where id = s.id; p_n := p_n - v_abs; end if;
    if p_n > 0 then perform offensive_ouvrir_contre(o.id, p_n); end if;
  else
    -- la contre-offensive est repoussée : elle se ferme, le surplus de l'attaquant repart à l'attaque
    if s.fini_le is null then perform siege_fermer(s.id, 'repoussee'); end if;
    select id into v_tete from front_sieges where offensive_id = o.id and attaquant = o.attaquant and fini_le is null for update;
    if v_tete is not null then
      update front_sieges set energie_mise = energie_mise + p_n, derniere_vague = now() where id = v_tete;
      v_reste := siege_appliquer(v_tete, p_n);
      update front_sieges set attente = attente + v_reste where id = v_tete and fini_le is null;
    else
      perform offensive_ouvrir_tete(o.id, p_n);   -- la tête était tombée : elle repart
    end if;
  end if;
end $f$;

-- ---------- après une prise (appelé par siege_conquerir) ----------
create or replace function public.offensive_apres_prise(p_siege bigint, p_attente integer) returns void
language plpgsql security definer set search_path to 'public' as $f$
declare s front_sieges; o front_offensives;
begin
  select * into s from front_sieges where id = p_siege;
  select * into o from front_offensives where id = s.offensive_id for update;
  if o.id is null then return; end if;
  if o.fini_le is not null then perform siege_rendre_energie(s.attaquant, p_attente); return; end if;
  if s.attaquant = o.attaquant then
    update front_offensives set prises = prises + 1, rang = rang + 1 where id = o.id;
    perform offensive_ouvrir_tete(o.id, p_attente);
  else
    update front_offensives set perdues = perdues + 1, rang_mise = rang_mise + 1 where id = o.id;
    if o.rang_mise + 1 > array_length(o.mises, 1) then
      perform siege_rendre_energie(s.attaquant, p_attente);
      perform offensive_finir(o.id, 'retournee');
    else
      perform offensive_ouvrir_contre(o.id, p_attente);
    end if;
  end if;
end $f$;

-- ---------- après une fermeture (appelé par siege_fermer) ----------
create or replace function public.offensive_apres_fermeture(p_siege bigint, p_resultat text) returns void
language plpgsql security definer set search_path to 'public' as $f$
declare s front_sieges; o front_offensives; v_autre boolean;
begin
  if p_resultat in ('repoussee', 'fin_offensive', 'conquise') then return; end if;
  select * into s from front_sieges where id = p_siege;
  select * into o from front_offensives where id = s.offensive_id and fini_le is null for update;
  if o.id is null then return; end if;
  -- l'autre sens est-il encore ouvert ?
  v_autre := exists (select 1 from front_sieges where offensive_id = o.id and fini_le is null and id <> p_siege);
  if s.attaquant = o.attaquant then
    if p_resultat in ('proprio_change', 'prise_par_autre', 'liberee') then   -- la cible n'est plus à prendre : on passe à la suivante
      update front_offensives set rang = rang + 1 where id = o.id;
      perform offensive_ouvrir_tete(o.id, 0);
    elsif p_resultat = 'tombee' and v_autre then
      null;   -- pas de fuite : 24 h sans vague n'arrêtent pas une contre-offensive en cours
    else   -- tombée, abandon, clôture
      perform offensive_finir(o.id, case p_resultat when 'abandon' then 'dissoute' else p_resultat end);
    end if;
  else
    if p_resultat in ('proprio_change', 'prise_par_autre', 'liberee') then   -- la commune mise en jeu n'est plus à l'attaquant
      update front_offensives set rang_mise = rang_mise + 1 where id = o.id;
    end if;
    if not v_autre then perform offensive_finir(o.id, 'tombee'); end if;   -- plus personne ne pousse
  end if;
end $f$;

-- une vague directe sur un siège d'offensive : la jauge n'a qu'un sens à la fois
create or replace function public.offensive_garde_vague(p_siege bigint) returns void
language plpgsql stable security definer set search_path to 'public' as $f$
declare s front_sieges; o front_offensives; v_nom text;
begin
  select * into s from front_sieges where id = p_siege;
  if s.offensive_id is null then return; end if;
  select * into o from front_offensives where id = s.offensive_id and fini_le is null;
  if o.id is null then return; end if;
  if s.attaquant = o.attaquant then
    select c.nom into v_nom from front_sieges f join communes c on c.code = f.commune_code where f.offensive_id = o.id and f.attaquant = o.defenseur and f.fini_le is null;
    if v_nom is not null then
      raise exception 'Ton adversaire pousse sur % : repousse-le d''abord, depuis ton offensive', v_nom; end if;
  else
    select c.nom into v_nom from front_sieges f join communes c on c.code = f.commune_code where f.offensive_id = o.id and f.attaquant = o.attaquant and f.fini_le is null and f.degats > 0;
    if v_nom is not null then raise exception 'Vide d''abord la jauge de % : renforce-la', v_nom; end if;
  end if;
end $f$;

-- ---------- ce que voient les joueurs ----------
create or replace function public.offensive_vue(p_o bigint) returns jsonb
language plpgsql stable security definer set search_path to 'public' as $f$
declare o front_offensives; v_tete bigint; v_contre bigint;
begin
  select * into o from front_offensives where id = p_o;
  if o.id is null then return null; end if;
  select id into v_tete from front_sieges where offensive_id = p_o and attaquant = o.attaquant and fini_le is null;
  select id into v_contre from front_sieges where offensive_id = p_o and attaquant = o.defenseur and fini_le is null;
  return jsonb_build_object('id', o.id, 'cree_le', o.cree_le, 'fini_le', o.fini_le, 'resultat', o.resultat,
    'attaquant', o.attaquant, 'attaquant_pseudo', (select pseudo from joueurs where id = o.attaquant),
    'defenseur', o.defenseur, 'defenseur_pseudo', (select pseudo from joueurs where id = o.defenseur),
    'prises', o.prises, 'perdues', o.perdues, 'rang', o.rang, 'rang_mise', o.rang_mise,
    'elan_pct', round(100 * least(offensive_n('elan_max', 0.2), offensive_n('elan', 0.05) * o.prises)),
    'elan_contre_pct', round(100 * least(offensive_n('elan_max', 0.2), offensive_n('elan', 0.05) * o.perdues)),
    'cibles', (select jsonb_agg(jsonb_build_object('code', c.code, 'nom', c.nom, 'tier', c.tier, 'dept', c.departement,
                 'resistance', round(coalesce(siege_resistance(c.code, o.attaquant), siege_tier_n('resistance', c.tier))),
                 'etat', case when po.joueur_id = o.attaquant then 'prise' when x.i = o.rang and o.fini_le is null then 'en_cours' when x.i > o.rang then 'a_venir' else 'sautee' end) order by x.i)
                 from unnest(o.cibles) with ordinality x(code, i) join communes c on c.code = x.code left join possessions po on po.commune_code = c.code),
    'mises', (select jsonb_agg(jsonb_build_object('code', c.code, 'nom', c.nom, 'tier', c.tier, 'dept', c.departement,
                 'etat', case when po.joueur_id = o.defenseur then 'perdue' when x.i = o.rang_mise and v_contre is not null then 'attaquee' when po.joueur_id = o.attaquant then 'en_jeu' else 'sortie' end) order by x.i)
                 from unnest(o.mises) with ordinality x(code, i) join communes c on c.code = x.code left join possessions po on po.commune_code = c.code),
    'tete', case when v_tete is not null then siege_vue(v_tete) end,
    'contre', case when v_contre is not null then siege_vue(v_contre) end);
end $f$;

create or replace function public.mon_offensive() returns jsonb
language sql stable security definer set search_path to 'public' as $f$
  select offensive_vue((select id from front_offensives where attaquant = auth.uid() and fini_le is null)) $f$;

create or replace function public.offensives_contre_moi() returns jsonb
language sql stable security definer set search_path to 'public' as $f$
  select coalesce(jsonb_agg(offensive_vue(o.id) order by o.cree_le), '[]'::jsonb) from front_offensives o where o.defenseur = auth.uid() and o.fini_le is null $f$;

-- le panneau de sélection : ce que ça coûte, ce que tu mises, ou pourquoi ça ne part pas
create or replace function public.offensive_estimer(p_codes text[]) returns jsonb
language plpgsql stable security definer set search_path to 'public' as $f$
declare v_uid uuid := auth.uid(); v_n integer := coalesce(array_length(p_codes, 1), 0); v_mises text[];
begin
  if v_uid is null then raise exception 'Non connecté'; end if;
  v_mises := case when v_n >= 1 then offensive_mises(v_uid, p_codes[1], greatest(v_n, 2)) else '{}'::text[] end;
  return jsonb_build_object('ouvert', offensives_ouvertes(v_uid), 'refus', offensive_refus(v_uid, p_codes), 'max', offensive_n('max', 5),
    'pose', siege_n('pose') * v_n, 'elan', offensive_n('elan', 0.05), 'elan_max', offensive_n('elan_max', 0.2), 'base_km', offensive_n('base_km', 20),
    'cibles', (select coalesce(jsonb_agg(jsonb_build_object('code', c.code, 'nom', c.nom, 'tier', c.tier,
                 'resistance', round(coalesce(siege_resistance(c.code, v_uid), siege_tier_n('resistance', c.tier)))) order by x.i), '[]'::jsonb)
                 from unnest(p_codes) with ordinality x(code, i) join communes c on c.code = x.code),
    'mises', (select coalesce(jsonb_agg(jsonb_build_object('code', c.code, 'nom', c.nom, 'tier', c.tier) order by x.i), '[]'::jsonb)
                from unnest(v_mises) with ordinality x(code, i) join communes c on c.code = x.code));
end $f$;

-- ---------- les actions ----------
create or replace function public.offensive_lancer(p_codes text[], p_energie integer) returns jsonb
language plpgsql security definer set search_path to 'public' as $f$
declare v_uid uuid := auth.uid(); v_refus text; v_n integer; v_cout integer; v_o bigint; v_id bigint; v_reste integer; v_def uuid; v_mises text[];
begin
  if v_uid is null then raise exception 'Non connecté'; end if;
  if p_energie is null or p_energie < 1 then raise exception 'Mets au moins 1 énergie'; end if;
  if p_energie > siege_n('vague_max') then raise exception 'Au plus % énergies par vague', siege_n('vague_max')::int; end if;
  perform 1 from joueurs where id = v_uid for update;   -- deux lancements en même temps : l'un attend l'autre
  v_refus := offensive_refus(v_uid, p_codes);
  if v_refus is not null then raise exception '%', v_refus; end if;
  v_n := array_length(p_codes, 1);
  v_mises := offensive_mises(v_uid, p_codes[1], v_n);
  select joueur_id into v_def from possessions where commune_code = p_codes[1];
  v_cout := siege_n('pose')::int * v_n + p_energie;
  if not front_energie_depenser(v_uid, v_cout) then raise exception 'Énergie insuffisante (% requise)', v_cout; end if;
  insert into front_offensives (attaquant, defenseur, cibles, mises) values (v_uid, v_def, p_codes, v_mises) returning id into v_o;
  v_id := offensive_ouvrir_tete(v_o, 0);
  if v_id is null then raise exception 'Aucune de ces communes n''est attaquable'; end if;
  update front_sieges set energie_mise = energie_mise + p_energie, derniere_vague = now() where id = v_id;
  v_reste := siege_appliquer(v_id, p_energie);
  update front_sieges set attente = attente + v_reste where id = v_id and fini_le is null;
  perform quete_noter(v_uid, 'siege_vague', 1);
  perform notifier_joueur(v_def, '⚔️ Offensive sur ' || v_n || ' de tes communes',
    coalesce((select pseudo from joueurs where id = v_uid), 'Un joueur') || ' vise ' || (select string_agg(c.nom, ', ' order by x.i) from unnest(p_codes) with ordinality x(code, i) join communes c on c.code = x.code)
    || '. Renforce la première : si tu vides sa jauge, tu peux lui prendre ' || (select string_agg(c.nom, ', ' order by x.i) from unnest(v_mises) with ordinality x(code, i) join communes c on c.code = x.code) || '.',
    './?onglet=defense', 'offensive-' || v_o);
  return offensive_vue(v_o);
end $f$;

-- une vague : si le défenseur pousse sur une de mes communes, elle le repousse d'abord ; sinon elle attaque
create or replace function public.offensive_vague(p_energie integer) returns jsonb
language plpgsql security definer set search_path to 'public' as $f$
declare v_uid uuid := auth.uid(); o front_offensives; t front_sieges; k front_sieges;
begin
  if v_uid is null then raise exception 'Non connecté'; end if;
  select * into o from front_offensives where attaquant = v_uid and fini_le is null;   -- pas de verrou ici : les sièges d'abord, l'offensive ensuite
  if o.id is null then raise exception 'Tu n''as pas d''offensive en cours'; end if;
  select * into t from front_sieges where offensive_id = o.id and attaquant = v_uid and fini_le is null;
  select * into k from front_sieges where offensive_id = o.id and attaquant = o.defenseur and fini_le is null;
  if t.id is not null then update front_sieges set derniere_vague = now() where id = t.id; end if;   -- l'offensive reste en vie pendant qu'on repousse
  if k.id is not null then
    perform siege_renforcer(k.commune_code, o.defenseur, p_energie);   -- le surplus repart à l'attaque (offensive_surplus)
  elsif t.id is not null then
    perform siege_vague(t.commune_code, p_energie);
  else
    raise exception 'Ton offensive n''a plus de cible';
  end if;
  return offensive_vue(o.id);
end $f$;

-- se retirer : seulement quand la jauge est de mon côté
create or replace function public.offensive_dissoudre() returns jsonb
language plpgsql security definer set search_path to 'public' as $f$
declare v_uid uuid := auth.uid(); o front_offensives;
begin
  if v_uid is null then raise exception 'Non connecté'; end if;
  select * into o from front_offensives where attaquant = v_uid and fini_le is null;
  if o.id is null then raise exception 'Tu n''as pas d''offensive en cours'; end if;
  perform 1 from front_sieges where offensive_id = o.id and fini_le is null order by id for update;   -- les sièges d'abord, l'offensive ensuite
  select * into o from front_offensives where id = o.id and fini_le is null for update;
  if o.id is null then raise exception 'Tu n''as pas d''offensive en cours'; end if;
  if exists (select 1 from front_sieges where offensive_id = o.id and attaquant = o.defenseur and fini_le is null) then
    raise exception '% pousse sur ta commune : repousse sa contre-offensive avant de te retirer', coalesce((select pseudo from joueurs where id = o.defenseur), 'Le défenseur'); end if;
  perform offensive_finir(o.id, 'dissoute');
  return offensive_vue(o.id);
end $f$;

-- ---------- les droits ----------
do $d$ declare f text; begin
  foreach f in array array['offensive_n(text, numeric)', 'offensives_ouvertes(uuid)', 'offensive_interdite(text, text)', 'offensive_elan(uuid, text)',
      'offensive_mises(uuid, text, integer)', 'offensive_refus(uuid, text[])', 'offensive_finir(bigint, text)', 'offensive_ouvrir_tete(bigint, integer)',
      'offensive_ouvrir_contre(bigint, integer)', 'offensive_surplus(bigint, integer)', 'offensive_apres_prise(bigint, integer)',
      'offensive_apres_fermeture(bigint, text)', 'offensive_garde_vague(bigint)', 'offensive_vue(bigint)'] loop
    execute 'revoke all on function public.' || f || ' from public, anon, authenticated';
  end loop;
  foreach f in array array['mon_offensive()', 'offensives_contre_moi()', 'offensive_estimer(text[])', 'offensive_lancer(text[], integer)', 'offensive_vague(integer)', 'offensive_dissoudre()'] loop
    execute 'revoke all on function public.' || f || ' from public, anon';
    execute 'grant execute on function public.' || f || ' to authenticated';
  end loop;
end $d$;
revoke all on table public.front_offensives from anon, authenticated;

-- ---------- les six retouches du siège (sans effet tant qu'aucun siège n'a d'offensive_id) ----------
do $r$
declare d text;
begin
  -- 1. siege_conquerir : l'énergie qui attendait n'est pas rendue, elle suit ; puis l'offensive avance
  d := pg_get_functiondef('public.siege_conquerir'::regproc);
  if position('offensive_apres_prise' in d) = 0 then
    if position('perform siege_rendre_energie(s.attaquant, s.attente);' in d) = 0 then raise exception 'siege_conquerir : repère introuvable'; end if;
    d := replace(d, 'perform siege_rendre_energie(s.attaquant, s.attente);', 'if s.offensive_id is null then perform siege_rendre_energie(s.attaquant, s.attente); end if;   /* s4-15 */');
    d := regexp_replace(d, 'end;\s*\$function\$\s*$', E'  if s.offensive_id is not null then perform offensive_apres_prise(p_id, coalesce(s.attente, 0)); end if;   /* s4-15 */\nend; $function$\n');
    if position('offensive_apres_prise' in d) = 0 then raise exception 'siege_conquerir : fin introuvable'; end if;
    execute d;
  end if;
  -- 2. siege_fermer : l'offensive s'arrête ou passe à la suivante
  d := pg_get_functiondef('public.siege_fermer'::regproc);
  if position('offensive_apres_fermeture' in d) = 0 then
    d := regexp_replace(d, 'end;\s*\$function\$\s*$', E'  if s.offensive_id is not null then perform offensive_apres_fermeture(p_id, p_resultat); end if;   /* s4-15 */\nend; $function$\n');
    if position('offensive_apres_fermeture' in d) = 0 then raise exception 'siege_fermer : fin introuvable'; end if;
    execute d;
  end if;
  -- 3. siege_renforcer : le surplus d'un renfort (après avoir vidé la jauge) part de l'autre côté
  d := pg_get_functiondef('public.siege_renforcer'::regproc);
  if position('offensive_surplus' in d) = 0 then
    if position('v_recul numeric := 0;' in d) = 0 or position('for i in 1..p_energie loop' in d) = 0 or position('return siege_vue(s.id);' in d) = 0 then raise exception 'siege_renforcer : repère introuvable'; end if;
    d := replace(d, 'v_recul numeric := 0;', 'v_recul numeric := 0; v_utile integer;   /* s4-15 */');
    d := replace(d, 'for i in 1..p_energie loop', 'for i in 1..p_energie loop if v_utile is null and v_recul >= s.degats then v_utile := i - 1; end if;   /* s4-15 */');
    d := replace(d, 'return siege_vue(s.id);', 'if s.offensive_id is not null and coalesce(v_utile, p_energie) < p_energie then perform offensive_surplus(s.id, p_energie - v_utile); end if;   /* s4-15 */' || E'\n  return siege_vue(s.id);');
    execute d;
  end if;
  -- 4. siege_mult : l'élan
  d := pg_get_functiondef('public.siege_mult'::regproc);
  if position('offensive_elan' in d) = 0 then
    if position('return v_m;' in d) = 0 then raise exception 'siege_mult : repère introuvable'; end if;
    d := replace(d, 'return v_m;', 'return v_m * offensive_elan(p_uid, p_code);   /* s4-15 */');
    execute d;
  end if;
  -- 5. siege_abandonner : la commune de tête d'une offensive ne s'abandonne pas seule
  d := pg_get_functiondef('public.siege_abandonner'::regproc);
  if position('front_offensives' in d) = 0 then
    if position('perform siege_fermer(v_id, ''abandon'');' in d) = 0 then raise exception 'siege_abandonner : repère introuvable'; end if;
    d := replace(d, 'perform siege_fermer(v_id, ''abandon'');',
      'if exists (select 1 from front_sieges f join front_offensives o on o.id = f.offensive_id where f.id = v_id and o.fini_le is null and f.attaquant = o.attaquant) then raise exception ''Ce siège fait partie de ton offensive : dissous-la depuis ton QG''; end if;   /* s4-15 */'
      || E'\n  perform siege_fermer(v_id, ''abandon'');');
    execute d;
  end if;
  -- 6. siege_vague : une vague directe ne contourne pas la jauge à double sens
  d := pg_get_functiondef('public.siege_vague'::regproc);
  if position('offensive_garde_vague' in d) = 0 then
    if position('select id into v_id from front_sieges where attaquant = v_uid and commune_code = p_code and fini_le is null for update;' in d) = 0 then raise exception 'siege_vague : repère introuvable'; end if;
    d := replace(d, 'select id into v_id from front_sieges where attaquant = v_uid and commune_code = p_code and fini_le is null for update;',
      'select id into v_id from front_sieges where attaquant = v_uid and commune_code = p_code and fini_le is null for update;' || E'\n  if v_id is not null then perform offensive_garde_vague(v_id); end if;   /* s4-15 */');
    execute d;
  end if;
end $r$;

commit;

-- Contrôle (à lire après l'installation) :
select (select valeur from public.config_jeu where cle = 'offensives') as reglages,
       (select count(*) from public.front_offensives) as offensives,
       (select count(*) from pg_proc p join pg_namespace n on n.oid = p.pronamespace where n.nspname = 'public' and (p.proname like 'offensive%' or p.proname = 'mon_offensive')) as fonctions,
       position('offensive_apres_prise' in pg_get_functiondef('public.siege_conquerir'::regproc)) > 0 as conquerir,
       position('offensive_apres_fermeture' in pg_get_functiondef('public.siege_fermer'::regproc)) > 0 as fermer,
       position('offensive_surplus' in pg_get_functiondef('public.siege_renforcer'::regproc)) > 0 as renforcer,
       position('offensive_elan' in pg_get_functiondef('public.siege_mult'::regproc)) > 0 as mult,
       position('front_offensives' in pg_get_functiondef('public.siege_abandonner'::regproc)) > 0 as abandonner,
       position('offensive_garde_vague' in pg_get_functiondef('public.siege_vague'::regproc)) > 0 as vague;
