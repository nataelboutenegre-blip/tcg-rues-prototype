-- s3-105 : le missile, un tir d'Artillerie (idée d'ASMFCB sur le Discord, 03/12/2026 ; « mets-la maintenant »).
-- Côté serveur, un missile est une ligne de `bombes` de niveau 0. Tout ce qui lit `bombes` le prend donc en compte
-- sans retouche : zone rouge sur la carte, +15 % aux attaques dans la zone, alertes, sièges longs plus rapides à partir
-- du 6/12, direct. Tiré depuis l'Artillerie (pas de Centre, pas de préparation), 5 km de rayon, 15 lingots, un tir par
-- 24 h et par joueur, zone active 12 h, 0 point au classement.
-- La différence avec la bombe (demande de Nataël, 03/12 à 18 h 07) : la bombe DÉTRUIT, le missile AFFAIBLIT. Il ne souffle
-- rien : les garnisons de la zone perdent la moitié de leur énergie et ne peuvent pas être renforcées tant que la zone
-- est active ; Forteresses, Artilleries, Centrale de clan et Banques ne sont pas touchées.
begin;

update config_jeu set valeur = (valeur::jsonb || '{"missiles_ouverts": 1, "missile_prix": 15, "missile_rayon_km": 5, "missile_duree_h": 12, "missile_recharge_h": 24, "missile_garnison": 0.5}'::jsonb)::text
 where cle = 'batiments';
update config_jeu set valeur = (valeur::jsonb || '{"bombe_0": 0}'::jsonb)::text where cle = 'score_s2';   -- sinon 300 points par missile (repli sur « bombe »)

create or replace function public.missiles_ouverts() returns boolean
 language sql stable security definer set search_path to 'public' as $function$
  select artilleries_ouvertes() and bombes_ouvertes() and coalesce(batiment_reglage('missiles_ouverts'), 0) >= 1;
$function$;

-- quand le joueur pourra tirer de nouveau (null : il n'a jamais tiré)
create or replace function public.missile_pret_le(p_uid uuid) returns timestamptz
 language sql stable security definer set search_path to 'public' as $function$
  select max(b.le) + make_interval(hours => coalesce(batiment_reglage('missile_recharge_h'), 24)::integer)
    from bombes b where b.lanceur = p_uid and b.niveau = 0;
$function$;

create or replace function public.missile_refus(p_uid uuid, p_lat double precision, p_lon double precision) returns text
 language plpgsql stable security definer set search_path to 'public' as $function$
declare
  a record; z record;
  v_r numeric := coalesce(batiment_reglage('missile_rayon_km'), 5);
  v_pret timestamptz;
  v_s integer;
begin
  select b.pret_le, batiment_portee(b) portee, dist_km(k.latitude, k.longitude, p_lat, p_lon) km into a
    from batiments b join communes k on k.code = b.commune_code
   where b.joueur_id = p_uid and b.type = 'artillerie';
  if a.pret_le is null then return 'Il te faut une Artillerie pour tirer un missile'; end if;
  if a.pret_le > now() then return 'Ton Artillerie est en chantier : elle ne peut pas tirer'; end if;
  if a.km > a.portee then
    return format('Hors de portée : %s km de ton Artillerie (%s km au plus)', round(a.km::numeric), a.portee::integer);
  end if;
  v_pret := missile_pret_le(p_uid);
  if v_pret > now() then
    v_s := ceil(extract(epoch from v_pret - now()))::integer;
    return format('Ton Artillerie recharge : prochain missile dans %s', case when v_s >= 3600 then (v_s / 3600) || ' h ' || lpad(((v_s % 3600) / 60)::text, 2, '0') else greatest(1, v_s / 60) || ' min' end);
  end if;
  select k.nom into z from bombes b join communes k on k.code = b.cible_code
   where b.fin > now() and dist_km(b.lat, b.lon, p_lat, p_lon) < b.rayon_km + v_r
   order by b.le desc limit 1;
  if z.nom is not null then return format('Cette zone est déjà bombardée (%s)', z.nom); end if;
  return null;
end;
$function$;

create or replace function public.missile_tirer(p_code text) returns jsonb
 language plpgsql security definer set search_path to 'public' as $function$
declare
  v_uid uuid := auth.uid();
  v_c record;
  v_r numeric := coalesce(batiment_reglage('missile_rayon_km'), 5);
  v_prix numeric := coalesce(batiment_reglage('missile_prix'), 15);
  v_h integer := coalesce(batiment_reglage('missile_duree_h'), 12)::integer;
  v numeric;
  v_refus text;
  v_id bigint;
  v_g integer; v_nb integer;
  v_part numeric := least(greatest(coalesce(batiment_reglage('missile_garnison'), 0.5), 0), 1);
  v_e integer;
begin
  if v_uid is null then raise exception 'Non connecte'; end if;
  if not missiles_ouverts() then raise exception 'Les missiles ne sont pas encore ouverts'; end if;
  perform 1 from joueurs where id = v_uid for update;
  select code, nom, departement, latitude::double precision lat, longitude::double precision lon into v_c from communes where code = p_code;
  if v_c.code is null or v_c.lat is null then raise exception 'Commune inconnue'; end if;
  perform pg_advisory_xact_lock(hashtext('bombe_lacher'));   -- bombes et missiles passent l'un après l'autre
  v_refus := missile_refus(v_uid, v_c.lat, v_c.lon);
  if v_refus is not null then raise exception '%', v_refus; end if;
  v := lingots_figer(v_uid);
  if v < v_prix then raise exception 'Il te faut % lingots (tu en as %)', v_prix::integer, floor(v)::integer; end if;
  update joueurs set lingots = lingots - v_prix where id = v_uid;

  insert into bombes(lanceur, cible_code, lat, lon, niveau, rayon_km, fin)
  values (v_uid, v_c.code, v_c.lat, v_c.lon, 0, v_r, now() + make_interval(hours => v_h))
  returning id into v_id;

  -- l'Artillerie a tiré : visible 24 h
  update batiments set devoile_jusqua = now() + make_interval(hours => coalesce(batiment_reglage('artillerie_devoile_h'), 24)::integer)
   where joueur_id = v_uid and type = 'artillerie';

  -- le missile affaiblit : chaque garnison de la zone perd la moitié de son énergie (rien n'est détruit)
  with av as (
    select g.commune_code, g.joueur_id, ceil(g.energie * v_part)::integer perdu
      from front_garnisons g join communes k on k.code = g.commune_code
     where g.energie > 0 and dist_km(k.latitude, k.longitude, v_c.lat, v_c.lon) <= v_r
       for update of g),
  maj as (
    update front_garnisons g set energie = g.energie - av.perdu from av where g.commune_code = av.commune_code
    returning 1),
  ins as (
    insert into bombes_degats(bombe_id, joueur_id, garnisons, energie)
    select v_id, av.joueur_id, count(*), coalesce(sum(av.perdu), 0) from av group by av.joueur_id
    returning 1)
  update bombes set touchees = (select jsonb_agg(jsonb_build_object('c', av.commune_code, 'j', av.joueur_id)) from av)
   where id = v_id;

  select coalesce(sum(garnisons), 0), coalesce(sum(energie), 0) into v_g, v_e from bombes_degats where bombe_id = v_id;
  select count(*) into v_nb from communes k
   where k.latitude between v_c.lat - v_r / 110.0 and v_c.lat + v_r / 110.0
     and dist_km(k.latitude, k.longitude, v_c.lat, v_c.lon) <= v_r;
  update bombes set garnisons = v_g, forteresses = 0, communes = v_nb where id = v_id;

  return jsonb_build_object('id', v_id, 'code', v_c.code, 'nom', v_c.nom, 'dept', v_c.departement,
    'rayon', v_r::integer, 'communes', v_nb, 'garnisons', v_g, 'energie', v_e,
    'bonus', round(batiment_reglage('bombe_bonus') * 100)::integer, 'duree_h', v_h,
    'fin', now() + make_interval(hours => v_h), 'pret_le', missile_pret_le(v_uid));
end;
$function$;

-- une garnison ne se pose ni ne se renforce dans une zone : 24 h après une bombe (inchangé), le temps de la zone après un missile
create or replace function public.bombe_garnison_bloquee(p_code text) returns timestamp with time zone
 language sql stable security definer set search_path to 'public' as $function$
  select max(case when b.niveau = 0 then b.fin else b.le + make_interval(hours => coalesce(batiment_reglage('bombe_garnison_h'), 24)::integer) end)
    from bombes b, communes k
   where k.code = p_code
     and coalesce(batiment_reglage('bombe_garnison_h'), 24) > 0
     and case when b.niveau = 0 then b.fin > now()
              else b.le > now() - make_interval(hours => coalesce(batiment_reglage('bombe_garnison_h'), 24)::integer) end
     and k.latitude between b.lat - b.rayon_km / 110.0 and b.lat + b.rayon_km / 110.0
     and dist_km(k.latitude, k.longitude, b.lat, b.lon) <= b.rayon_km;
$function$;

-- l'état du missile avec celui de l'Artillerie (mes_batiments le renvoie au jeu)
do $do$
declare d text; a text := $a$'malus', round(coalesce(siege_n('prox_aucune'), 0.8), 2)));$a$;
begin
  select pg_get_functiondef(oid) into d from pg_proc where proname = 'artillerie_infos' and pronamespace = 'public'::regnamespace;
  if position('missile_pret_le' in d) > 0 then return; end if;
  if position(a in d) = 0 then raise exception 'artillerie_infos : repère introuvable'; end if;
  d := replace(d, a, $b$'malus', round(coalesce(siege_n('prox_aucune'), 0.8), 2)),
    'missile', jsonb_build_object('ouvert', missiles_ouverts(),   /* s3-105 */
        'prix', coalesce(batiment_reglage('missile_prix'), 15)::integer,
        'rayon_km', coalesce(batiment_reglage('missile_rayon_km'), 5)::integer,
        'duree_h', coalesce(batiment_reglage('missile_duree_h'), 12)::integer,
        'recharge_h', coalesce(batiment_reglage('missile_recharge_h'), 24)::integer,
        'pret_le', missile_pret_le(p_uid)));$b$);
  execute d;
end $do$;

revoke all on function public.missiles_ouverts(), public.missile_pret_le(uuid), public.missile_refus(uuid, double precision, double precision), public.missile_tirer(text) from public, anon;
grant execute on function public.missiles_ouverts(), public.missile_tirer(text) to authenticated;

commit;

select missiles_ouverts() ouverts,
       (select valeur::jsonb ->> 'missile_prix' from config_jeu where cle = 'batiments') prix,
       (select valeur::jsonb ->> 'bombe_0' from config_jeu where cle = 'score_s2') points,
       (select proacl::text from pg_proc where proname = 'missile_tirer') droits;
