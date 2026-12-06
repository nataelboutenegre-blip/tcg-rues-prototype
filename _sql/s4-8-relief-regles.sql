-- s4-8 (6/12/2026) : les règles de relief (idée de H34VEN, chiffres validés par Nataël le 6/12 à 21 h 13).
-- ÉTEINT : rien ne change tant que config_jeu 'siege' -> relief -> actif vaut 0. Allumage : s4-9-relief-allumer.sql.
--
-- 1. La pente : le dénivelé se mesure entre l'altitude moyenne de la cible et celle de la commune de l'attaquant
--    la plus proche (dans les 20 km ; en outre-mer, dans le même territoire, comme communes_proches).
--    Monter : +10 % d'énergie par 250 m (plafond +60 %). Descendre : −5 % par 250 m (plafond −20 %).
--    Sans commune à 20 km (Artillerie, Port), pas de pente. En jeu : siege_mult est divisé par ce coût.
-- 2. La zone de forteresse : la portée porte 10 % plus loin par 250 m quand la forteresse est plus haute que la commune,
--    10 % moins loin quand elle est plus basse ; entre la moitié et 1,5 fois la portée normale.
--
-- Altitudes : _donnees/relief/altitudes.json (relief.py, Terrain Tiles), chargé par pg_net depuis GitHub.
-- Mesures du 6/12 sur 600 sièges réels : 4 % montent de 250 m ou plus, 1 % de 500 m ou plus ; 2 % descendent de 250 m ou plus.
-- 88 forteresses : 131 communes couvertes en moyenne, 130 avec le relief ; 2 forteresses changent de plus de 30 %.

-- ---------- 0. les altitudes (à lancer seul, puis attendre quelques secondes) ----------
-- select net.http_get('https://raw.githubusercontent.com/nataelboutenegre-blip/tcg-rues-prototype/main/_donnees/relief/altitudes.json') as id;
-- puis remplacer :ID ci-dessous par cet id. (Appliqué le 6/12 vers 21 h 40 avec la réponse 36077 ; 65 218 altitudes.)

create table if not exists public.altitudes (
  code text primary key,
  mn integer not null,     -- point le plus bas (m)
  moy integer not null,    -- altitude moyenne (m) : celle des règles
  mx integer not null      -- sommet (m), plafonné (voir relief.py)
);
alter table public.altitudes enable row level security;
drop policy if exists altitudes_lecture on public.altitudes;
create policy altitudes_lecture on public.altitudes for select to anon, authenticated using (true);

insert into public.altitudes (code, mn, moy, mx)
select key, (value->>0)::int, (value->>1)::int, (value->>2)::int
  from jsonb_each((select content::jsonb from net._http_response where id = :ID and status_code = 200))
on conflict (code) do update set mn = excluded.mn, moy = excluded.moy, mx = excluded.mx;

-- ---------- 1. les réglages (éteints) ----------
update config_jeu
   set valeur = (valeur::jsonb || jsonb_build_object('relief', jsonb_build_object(
         'actif', 0, 'pas_m', 250, 'rayon_km', 20,
         'monte', 0.10, 'monte_max', 0.60, 'descend', 0.05, 'descend_max', 0.20,
         'forteresse', 0.10, 'forteresse_min', 0.5, 'forteresse_max', 1.5)))::text
 where cle = 'siege' and not (valeur::jsonb ? 'relief');

create or replace function public.relief_n(p_cle text, p_defaut numeric) returns numeric
 language sql stable security definer set search_path to 'public'
as $f$ select coalesce((siege_cfg()->'relief'->>p_cle)::numeric, p_defaut) $f$;

create or replace function public.relief_actif() returns boolean
 language sql stable security definer set search_path to 'public'
as $f$ select relief_n('actif', 0) >= 1 $f$;

-- ---------- 2. la pente ----------
-- la commune du joueur la plus proche de la cible (son « point de départ »), avec les altitudes
create or replace function public.relief_pente(p_uid uuid, p_code text) returns jsonb
 language plpgsql stable security definer set search_path to 'public'
as $f$
declare c communes; v_h integer; v_r numeric := relief_n('rayon_km', 20); v_dl numeric; v_dg numeric;
  d record; v_delta integer; v_pas numeric := relief_n('pas_m', 250); v_cout numeric;
begin
  select * into c from communes where code = p_code;
  if c.code is null then return null; end if;
  select moy into v_h from altitudes where code = p_code;
  if v_h is null then return null; end if;
  if length(c.departement) = 3 then   -- outre-mer : tout le territoire compte (comme communes_proches)
    select k.code, k.nom, a.moy into d
      from possessions p join communes k on k.code = p.commune_code join altitudes a on a.code = k.code
     where p.joueur_id = p_uid and k.departement = c.departement and k.code <> p_code
     order by power(k.latitude - c.latitude, 2) + power((k.longitude - c.longitude) * cos(radians(c.latitude)), 2) limit 1;
  else
    if c.latitude is null then return null; end if;
    v_dl := v_r / 111.19; v_dg := v_r / (111.19 * cos(radians(c.latitude)));
    select k.code, k.nom, a.moy into d
      from communes k join possessions p on p.commune_code = k.code join altitudes a on a.code = k.code
     where k.latitude between c.latitude - v_dl and c.latitude + v_dl
       and k.longitude between c.longitude - v_dg and c.longitude + v_dg
       and k.code <> p_code and p.joueur_id = p_uid
       and 111.19 * sqrt(power(k.latitude - c.latitude, 2) + power((k.longitude - c.longitude) * cos(radians(c.latitude)), 2)) <= v_r
     order by power(k.latitude - c.latitude, 2) + power((k.longitude - c.longitude) * cos(radians(c.latitude)), 2) limit 1;
  end if;
  if d.code is null then return null; end if;
  v_delta := v_h - d.moy;
  v_cout := case when v_delta > 0 then 1 + least(relief_n('monte_max', 0.6), relief_n('monte', 0.1) * v_delta / v_pas)
                 else 1 - least(relief_n('descend_max', 0.2), relief_n('descend', 0.05) * (-v_delta) / v_pas) end;
  return jsonb_build_object('depart', d.code, 'depart_nom', d.nom, 'depart_alt', d.moy, 'cible_alt', v_h,
                            'delta', v_delta, 'cout', round(v_cout, 3), 'pct', round((v_cout - 1) * 100)::integer);
end $f$;
grant execute on function public.relief_pente(uuid, text) to authenticated;

-- ---------- 3. la zone de forteresse ----------
create or replace function public.forteresse_portee_vers(b batiments, p_code text) returns numeric
 language plpgsql stable security definer set search_path to 'public'
as $f$
declare v_p numeric := batiment_portee(b); v_hf integer; v_hc integer;
begin
  if v_p is null or not relief_actif() or b.type <> 'forteresse' then return v_p; end if;
  select moy into v_hf from altitudes where code = b.commune_code;
  select moy into v_hc from altitudes where code = p_code;
  if v_hf is null or v_hc is null then return v_p; end if;
  return v_p * least(relief_n('forteresse_max', 1.5), greatest(relief_n('forteresse_min', 0.5),
                     1 + relief_n('forteresse', 0.1) * (v_hf - v_hc) / relief_n('pas_m', 250)));
end $f$;

-- ---------- 4. les branchements ----------
create or replace function pg_temp.retouche(f text, a text, b text) returns void language plpgsql as $r$
declare d text;
begin
  select pg_get_functiondef(p.oid) into d from pg_proc p where p.proname = f and p.pronamespace = 'public'::regnamespace;
  if d is null then raise exception 'retouche % : fonction introuvable', f; end if;
  if position(b in d) > 0 then return; end if;
  if position(a in d) = 0 then raise exception 'retouche % : repère introuvable (%)', f, left(a, 70); end if;
  execute replace(d, a, b);
end $r$;

-- la pente dans la force du siège (seulement quand une commune du joueur est à 20 km)
select pg_temp.retouche('siege_mult',
  '  if exists (select 1 from bombes z join communes c on c.code = p_code where z.fin > now()',
  '  if v_proches > 0 and relief_actif() then   -- s4-8 : la pente
    v_m := v_m / coalesce((relief_pente(p_uid, p_code)->>''cout'')::numeric, 1);
  end if;
  if exists (select 1 from bombes z join communes c on c.code = p_code where z.fin > now()');
-- la zone de forteresse selon le relief (les trois endroits qui la mesurent)
select pg_temp.retouche('siege_mult', '<= batiment_portee(b))', '<= forteresse_portee_vers(b, p_code))');
select pg_temp.retouche('bonus_batiments', '<= batiment_portee(b)', '<= forteresse_portee_vers(b, p_code)');
select pg_temp.retouche('batiments_effet', '<= batiment_portee(b)', '<= forteresse_portee_vers(b, p_code)');
-- l'aperçu du siège dit la pente au joueur
select pg_temp.retouche('siege_apercu',
  '    ''port'', case when troupes_actives() then port_couvre(v_uid, p_code) end,',
  '    ''port'', case when troupes_actives() then port_couvre(v_uid, p_code) end,
    ''pente'', case when relief_actif() and communes_proches(v_uid, p_code, 20) > 0 then relief_pente(v_uid, p_code) end,   /* s4-8 */');
-- le jeu lit les réglages du relief avec ceux des bâtiments (BATIMENTS.relief)
select pg_temp.retouche('mes_batiments', '|| port_infos(v_uid);', '|| port_infos(v_uid) || jsonb_build_object(''relief'', siege_cfg()->''relief'');   -- s4-8');
