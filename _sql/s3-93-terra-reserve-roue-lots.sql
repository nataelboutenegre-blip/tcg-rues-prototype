-- s3-93 : Terra — réserve de paquets réglable (20), « Tout ouvrir », roue Terra à lots
-- Idée de Maroli (stacker les paquets pour les ouvrir en stream, une roue propre à Terra).
--
-- * Les jetons de paquet Terra montent jusqu'à terra_roue.reserve (3 si absent).
-- * terra_ouvrir_tout(p_pays) : ouvre d'un coup tous les paquets gratuits (20 au plus).
-- * La roue Terra a ses propres tours (terra_roue.tours_jour par jour, heure de Paris).
--   Lots : paquet garanti (au moins une rare), paquet d'un département au hasard,
--   paquet du département de ton choix, des TP, des jetons de paquet.
--   Rien ne change tant que terra_roue.lots n'est pas réglé (voir l'activation en bas).
-- L'ancienne roue « Au hasard » (terra_roue) reste en place pour les vieux onglets.

-- 1. La réserve
create or replace function public.terra_reserve() returns integer
language sql stable security definer set search_path = public as $$
  select greatest(3, least(50, coalesce((select (valeur::jsonb ->> 'reserve')::int from config_jeu where cle = 'terra_roue'), 3)));
$$;

create or replace function public.terra_jetons_lire(p_val numeric, p_maj timestamp with time zone)
returns numeric language sql stable set search_path = public as $$
  select case when p_val >= terra_reserve() then p_val
              else least(terra_reserve(), p_val + extract(epoch from (now() - p_maj)) / 1800.0) end;
$$;

create or replace function public.terra_statut()
 returns table(jetons numeric, prochain_dans integer, achetes_jour integer, achats_max integer, prix_paquet integer, solde integer, cartes integer, communes integer)
 language plpgsql stable security definer set search_path = public as $function$
declare
  v_uid uuid := auth.uid();
  j joueurs%rowtype;
  v numeric;
  v_jour date := (now() at time zone 'Europe/Paris')::date;
begin
  if v_uid is null then raise exception 'Non connecte'; end if;
  if not terra_ouverte() then raise exception 'Terra n''est pas encore ouvert'; end if;
  select * into j from joueurs where id = v_uid;
  if not found then raise exception 'Joueur inconnu'; end if;
  v := terra_jetons_lire(j.terra_jetons, j.terra_jetons_maj);
  return query select
    round(v, 3),
    case when v >= terra_reserve() then null else ceil((1 - (v - floor(v))) * 1800)::integer end,   -- s3-93
    case when j.paquets_achetes_date = v_jour then coalesce(j.paquets_achetes_jour, 0) else 0 end,
    5, 200, j.solde,
    (select coalesce(sum(t.exemplaires), 0)::integer from terra_collection t where t.joueur_id = v_uid),
    (select count(*)::integer from terra_collection t where t.joueur_id = v_uid and t.exemplaires > 0);
end;
$function$;

-- 2. Tout ouvrir : 20 paquets au plus, tirés en une fois (un appel par paquet prenait ~0,5 s chacun)
-- Mêmes règles qu'un paquet gratuit : France = 5 communes au hasard ; autre pays = rareté tirée
-- comme en France puis commune de cette rareté dans le pays. Pas de doublon dans un même paquet.
create or replace function public.terra_ouvrir_tout(p_pays text default 'FR')
returns jsonb language plpgsql security definer set search_path = public as $$
declare
  v_uid uuid := auth.uid(); j joueurs%rowtype; v numeric; n integer; i integer; k integer; essai integer;
  v_pays text := upper(coalesce(p_pays, 'FR'));
  v_tous text[]; v_par_tier jsonb; v_tiers text[]; v_cumul numeric[]; v_total numeric; v_x numeric; v_tier text; v_liste jsonb;
  v_paquet text[]; v_codes text[] := '{}'; v_code text; res jsonb := '[]'::jsonb; r record; vus text[] := '{}';
begin
  if v_uid is null then raise exception 'Non connecte'; end if;
  if not terra_ouverte() then raise exception 'Terra n''est pas encore ouvert'; end if;
  if v_pays not in ('FR', 'CH', 'BE', 'LU', 'ES') then raise exception 'Paquet inconnu'; end if;
  -- les communes du pays, rangées par rareté (une seule lecture de la table)
  select jsonb_object_agg(x.tier, x.codes) into v_par_tier from (
    select c.tier, to_jsonb(array_agg(c.code)) codes from communes c
     where c.departement in (select d.departement from (select distinct departement from communes) d where pays_de(d.departement) = v_pays)
     group by c.tier) x;
  select array_agg(e) into v_tous from (select jsonb_array_elements_text(val) e from jsonb_each(v_par_tier) t(k, val)) z;
  if v_tous is null then raise exception 'Ce paquet n''est pas encore ouvert'; end if;

  select * into j from joueurs where id = v_uid for update;
  if not found then raise exception 'Joueur inconnu'; end if;
  v := terra_jetons_lire(j.terra_jetons, j.terra_jetons_maj);
  n := least(20, floor(v)::int);
  if n < 1 then raise exception 'Pas de paquet gratuit disponible'; end if;
  update joueurs set terra_jetons = v - n, terra_jetons_maj = now() where id = v_uid;
  perform quete_noter(v_uid, 'terra_paquet', n);

  if v_pays <> 'FR' then
    select array_agg(f.tier order by f.tier), array_agg(f.cumul order by f.tier), max(f.total)
      into v_tiers, v_cumul, v_total
      from (select g.tier, sum(g.n) over (order by g.tier) as cumul, sum(g.n) over () as total
              from (select c.tier, count(*)::numeric as n from communes c where not est_etranger(c.departement) group by c.tier) g) f;
  end if;

  for i in 1..n loop
    v_paquet := '{}';
    for k in 1..5 loop
      essai := 0;
      loop
        essai := essai + 1;
        if v_pays = 'FR' then
          v_code := v_tous[1 + floor(random() * array_length(v_tous, 1))::int];
        else
          v_x := random() * v_total; v_tier := v_tiers[array_length(v_tiers, 1)];
          for r in select generate_subscripts(v_tiers, 1) as ix loop
            if v_x < v_cumul[r.ix] then v_tier := v_tiers[r.ix]; exit; end if;
          end loop;
          v_liste := v_par_tier -> v_tier;
          if v_liste is null or essai > 3 then
            v_code := v_tous[1 + floor(random() * array_length(v_tous, 1))::int];
          else
            v_code := v_liste ->> floor(random() * jsonb_array_length(v_liste))::int;
          end if;
        end if;
        exit when v_code <> all(v_paquet) or essai > 12;
      end loop;
      v_paquet := v_paquet || v_code;
    end loop;
    v_codes := v_codes || v_paquet;
  end loop;

  -- tout entre dans la collection en une fois
  for r in
    with tirage as (
      select u.code, u.ix, aurore_tirage(u.code) as aur from unnest(v_codes) with ordinality as u(code, ix)
    ), compte as (
      select t.code, count(*)::int nb, count(*) filter (where t.aur)::int naur from tirage t group by t.code
    ), avant as (
      select tc.commune_code, tc.exemplaires from terra_collection tc
       where tc.joueur_id = v_uid and tc.commune_code in (select compte.code from compte)
    ), ajout as (
      insert into terra_collection as tc (joueur_id, commune_code, exemplaires, aurore, origine)
      select v_uid, compte.code, compte.nb, compte.naur, 'paquet' from compte
      on conflict (joueur_id, commune_code) do update set exemplaires = tc.exemplaires + excluded.exemplaires,
                                                          aurore = tc.aurore + excluded.aurore
      returning tc.commune_code
    )
    select c.code::text as code, c.nom::text as nom, c.departement::text as departement, c.tier::text as tier,
           c.population::integer as population, coalesce(av.exemplaires, 0) as avant, c.rang::integer as rang,
           c.palier_total::integer as palier_total, c.latitude::double precision as latitude, c.longitude::double precision as longitude,
           t.aur as aurore, t.ix
      from tirage t
      join communes c on c.code = t.code
      left join avant av on av.commune_code = t.code
     where exists (select 1 from ajout)
     order by t.ix
  loop
    res := res || jsonb_build_array(jsonb_build_object(
      'code', r.code, 'nom', r.nom, 'departement', r.departement, 'tier', r.tier, 'population', r.population,
      'nouvelle', r.avant = 0 and not (r.code = any(vus)), 'rang', r.rang, 'palier_total', r.palier_total,
      'latitude', r.latitude, 'longitude', r.longitude, 'aurore', r.aurore, 'paquet', (r.ix - 1) / 5 + 1,
      'brillante', brillante_tirer(v_uid, r.code, 'paquet')));
    vus := vus || r.code;
  end loop;
  return jsonb_build_object('paquets', n, 'pays', v_pays, 'cartes', res);
end $$;

-- 3. La roue Terra
alter table public.terra_roue_tours add column if not exists lot text;
alter table public.terra_roue_tours add column if not exists departement text;
alter table public.terra_roue_tours add column if not exists attente boolean not null default false;
create index if not exists terra_roue_tours_joueur_le on public.terra_roue_tours (joueur_id, le);

-- donne des communes à un joueur, comme un paquet (aurores et brillantes comprises) ; interne
create or replace function public.terra_donner_codes(p_uid uuid, p_codes text[])
returns jsonb language plpgsql security definer set search_path = public as $$
declare r record; res jsonb := '[]'::jsonb;
begin
  for r in
    with tirage as (
      select u.code, aurore_tirage(u.code) as aur from unnest(p_codes) as u(code)
    ), avant as (
      select t.commune_code, t.exemplaires from terra_collection t
       where t.joueur_id = p_uid and t.commune_code in (select tirage.code from tirage)
    ), ajout as (
      insert into terra_collection as tc (joueur_id, commune_code, exemplaires, aurore, origine)
      select p_uid, tirage.code, 1, tirage.aur::integer, 'paquet' from tirage
      on conflict (joueur_id, commune_code) do update set exemplaires = tc.exemplaires + 1,
                                                          aurore = tc.aurore + excluded.aurore
      returning tc.commune_code, tc.exemplaires
    )
    select c.code::text as code, c.nom::text as nom, c.departement::text as departement, c.tier::text as tier,
           c.population::integer as population, coalesce(av.exemplaires, 0) = 0 as nouvelle, a.exemplaires::integer as exemplaires,
           c.rang::integer as rang, c.palier_total::integer as palier_total,
           c.latitude::double precision as latitude, c.longitude::double precision as longitude, ti.aur as aurore
      from ajout a
      join communes c on c.code = a.commune_code
      join tirage ti on ti.code = a.commune_code
      left join avant av on av.commune_code = a.commune_code
  loop
    res := res || jsonb_build_array(to_jsonb(r) || jsonb_build_object('brillante', brillante_tirer(p_uid, r.code, 'paquet')));
  end loop;
  return res;
end $$;
revoke all on function public.terra_donner_codes(uuid, text[]) from public, anon, authenticated;

create or replace function public.terra_roue_faits(p_uid uuid) returns integer
language sql stable security definer set search_path = public as $$
  select count(*)::int from terra_roue_tours t
   where t.joueur_id = p_uid and t.lot is not null
     and (t.le at time zone 'Europe/Paris')::date = (now() at time zone 'Europe/Paris')::date;
$$;
revoke all on function public.terra_roue_faits(uuid) from public, anon, authenticated;

create or replace function public.terra_roue_etat() returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare v_uid uuid := auth.uid(); cfg jsonb := terra_roue_reglages(); v_par int; v_faits int;
begin
  if v_uid is null then raise exception 'Non connecte'; end if;
  v_par := coalesce((cfg ->> 'tours_jour')::int, 3);
  v_faits := terra_roue_faits(v_uid);
  return jsonb_build_object(
    'active', cfg ? 'lots' and coalesce((cfg ->> 'ouverte')::int, 0) = 1,
    'par_jour', v_par, 'faits', v_faits, 'restants', greatest(0, v_par - v_faits),
    'attente', (select count(*) from terra_roue_tours t where t.joueur_id = v_uid and t.attente),
    'lots', cfg -> 'lots', 'tp', coalesce((cfg ->> 'tp')::int, 100), 'jetons', coalesce((cfg ->> 'jetons')::int, 2),
    'reserve', terra_reserve());
end $$;

-- 5 communes françaises : p_dep pour un département, p_rare pour une rare ou mieux garantie
create or replace function public.terra_codes_fr(p_dep text, p_rare boolean) returns text[]
language plpgsql volatile security definer set search_path = public as $$
declare v_codes text[] := '{}'; v_un text;
begin
  if p_rare then
    select c.code into v_un from communes c
     where c.tier in ('rare', 'epique', 'legendaire') and pays_de(c.departement) = 'FR'
       and (p_dep is null or c.departement = p_dep)
     order by random() limit 1;
    if v_un is not null then v_codes := array[v_un]; end if;
  end if;
  select v_codes || coalesce(array_agg(x.code), '{}') into v_codes from (
    select c.code from communes c
     where pays_de(c.departement) = 'FR' and (p_dep is null or c.departement = p_dep) and c.code <> all(v_codes)
     order by random() limit 5 - coalesce(array_length(v_codes, 1), 0)) x;
  return v_codes;
end $$;
revoke all on function public.terra_codes_fr(text, boolean) from public, anon, authenticated;

create or replace function public.terra_roue_tourner() returns jsonb
language plpgsql security definer set search_path = public as $$
declare
  v_uid uuid := auth.uid(); cfg jsonb := terra_roue_reglages(); j joueurs%rowtype;
  v_par int; v_total numeric := 0; v_x numeric; r record; v_lot text; v_dep text;
  v_cartes jsonb := '[]'::jsonb; v_tp int := 0; v_jet int := 0;
begin
  if v_uid is null then raise exception 'Non connecte'; end if;
  if not terra_ouverte() then raise exception 'Terra n''est pas encore ouvert'; end if;
  if not (cfg ? 'lots') or coalesce((cfg ->> 'ouverte')::int, 0) <> 1 then raise exception 'La roue Terra n''est pas ouverte'; end if;
  select * into j from joueurs where id = v_uid for update;   -- deux tours en même temps ne passent pas
  if not found then raise exception 'Joueur inconnu'; end if;
  v_par := coalesce((cfg ->> 'tours_jour')::int, 3);
  if terra_roue_faits(v_uid) >= v_par then raise exception 'Plus de tour de roue aujourd''hui, reviens demain'; end if;

  for r in select k, greatest(0, (cfg -> 'lots' ->> k)::numeric) w from jsonb_object_keys(cfg -> 'lots') k loop
    v_total := v_total + r.w;
  end loop;
  if v_total <= 0 then raise exception 'La roue Terra n''a pas de lots'; end if;
  v_x := random() * v_total;
  for r in select k, greatest(0, (cfg -> 'lots' ->> k)::numeric) w from jsonb_object_keys(cfg -> 'lots') k order by k loop
    v_lot := r.k;
    exit when v_x < r.w;
    v_x := v_x - r.w;
  end loop;

  if v_lot = 'garanti' then
    v_cartes := terra_donner_codes(v_uid, terra_codes_fr(null, true));
  elsif v_lot = 'departement' then
    select d.departement into v_dep from (select distinct c.departement from communes c where pays_de(c.departement) = 'FR') d
     order by random() limit 1;
    v_cartes := terra_donner_codes(v_uid, terra_codes_fr(v_dep, false));
  elsif v_lot = 'choix' then
    null;   -- le joueur choisit son département avec terra_roue_choisir
  elsif v_lot = 'tp' then
    v_tp := coalesce((cfg ->> 'tp')::int, 100);
    perform set_config('terrafront.motif', 'terra_roue', true);
    update joueurs set solde = solde + v_tp where id = v_uid;
  elsif v_lot = 'jetons' then
    v_jet := coalesce((cfg ->> 'jetons')::int, 2);
    update joueurs set terra_jetons = terra_jetons_lire(j.terra_jetons, j.terra_jetons_maj) + v_jet, terra_jetons_maj = now() where id = v_uid;
  else
    raise exception 'Lot inconnu : %', v_lot;
  end if;

  insert into terra_roue_tours(joueur_id, pays, paye, bonus, lot, departement, attente)
  values (v_uid, 'FR', false, false, v_lot, v_dep, v_lot = 'choix');
  return jsonb_build_object('lot', v_lot, 'departement', v_dep, 'cartes', v_cartes, 'tp', v_tp, 'jetons', v_jet,
                            'restants', greatest(0, v_par - terra_roue_faits(v_uid)));
end $$;

create or replace function public.terra_roue_choisir(p_dep text) returns jsonb
language plpgsql security definer set search_path = public as $$
declare v_uid uuid := auth.uid(); v_id bigint;
begin
  if v_uid is null then raise exception 'Non connecte'; end if;
  if p_dep is null or not exists (select 1 from communes c where c.departement = p_dep and pays_de(c.departement) = 'FR') then
    raise exception 'Choisis un département';
  end if;
  perform 1 from joueurs where id = v_uid for update;
  select t.id into v_id from terra_roue_tours t where t.joueur_id = v_uid and t.attente order by t.le limit 1;
  if v_id is null then raise exception 'Pas de paquet de département à choisir'; end if;
  update terra_roue_tours set attente = false, departement = p_dep where id = v_id;
  return jsonb_build_object('lot', 'choix', 'departement', p_dep, 'cartes', terra_donner_codes(v_uid, terra_codes_fr(p_dep, false)));
end $$;

-- 4. Activation (à lancer après la mise en ligne du jeu) :
-- update config_jeu set valeur = ((valeur::jsonb) || '{"reserve":20,"tours_jour":3,"tp":100,"jetons":2,
--   "lots":{"garanti":30,"departement":25,"choix":5,"tp":25,"jetons":15}}')::text where cle = 'terra_roue';
-- Retour en arrière :
-- update config_jeu set valeur = ((valeur::jsonb) - 'lots' - 'reserve')::text where cle = 'terra_roue';
