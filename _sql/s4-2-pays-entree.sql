-- ===========================================================================
--  TerraFront — s4-2 : l'Italie, l'Allemagne, les Pays-Bas et le Portugal entrent dans le jeu
--  (JOUR J de la saison 4, après s4-1 et après la clôture de la saison 3)
--
--  ⚠️  À LANCER SEULEMENT LE JOUR DE L'OUVERTURE, quand le jeu sait les afficher
--  (interrupteur SAISON4_OUVERTE poussé). Dès ce fichier, les 19 297 communes sortent des paquets
--  du Front, comptent dans le pot, leurs 177 « départements » comptent au score, et les paquets
--  Terra Italie, Allemagne, Pays-Bas et Portugal s'ouvrent. Revenir en arrière est compliqué.
--
--  Prérequis (vérifiés : sinon rien ne se passe) :
--    - s4-1 passé (est_province_it, est_region_de, est_province_nl, est_district_pt, est_pays_s4) ;
--    - la réserve complète (photos-saison4.py : 19 297 communes, 177 « départements »).
--
--  En une seule transaction :
--    1. copie les communes de la réserve dans communes (avec leur photo) ;
--    2. numérote les cartes dans leur rareté, par pays (« n° 1 / 69 » pour Rome, « n° 1 / 94 » pour Berlin) ;
--       les numéros des autres pays ne bougent pas ;
--    3. les coefficients de population ; 4. le catalogue de la carte ; 5. les prix des paquets de département.
--  Rejouable : une commune déjà entrée n'est pas recopiée.
--
--  Contrôle attendu :
--    19297 | DE 10751, IT 7896, NL 342, PT 308 | 0 | 0 | true | Rome : legendaire n° 1 / 69 | Berlin : legendaire n° 1 / 94 | 177
-- ===========================================================================
begin;

do $$
declare
  v_n integer;
  v_c integer;
begin
  if to_regprocedure('public.est_pays_s4(text)') is null then
    raise exception 's4-1 n''est pas passé : rien n''a changé';
  end if;
  if not public.est_zone_front('IRM') or not public.est_zone_front('D21') or not public.est_zone_front('NNH')
     or not public.est_zone_front('P20') or public.est_pays_s4('16') or public.est_pays_s4('E28') then
    raise exception 'est_zone_front / est_pays_s4 ne reconnaissent pas les nouveaux pays : rien n''a changé';
  end if;
  if not public.est_micro_etat('SMR') or public.pays_de('LIE') <> 'CH' or public.pays_de('MLT') <> 'IT' then
    raise exception 's4-3 (micro-États) n''est pas passé : rien n''a changé';
  end if;
  if to_regclass('public.saison4_communes_attente') is null then
    raise exception 'La réserve de la saison 4 n''existe pas : rien n''a changé';
  end if;
  select count(*), count(distinct departement) into v_n, v_c from public.saison4_communes_attente;
  if v_n <> 19386 or v_c <> 181 then   -- s4-3 : + 89 communes de Saint-Marin, du Vatican, du Liechtenstein et de Malte
    raise exception 'Réserve incomplète : % communes dans % départements (il en faut 19 386 dans 181). Rien n''a changé', v_n, v_c;
  end if;
  select count(*) into v_n from public.saison4_communes_attente
   where case when departement in ('SMR', 'VAT', 'LIE', 'MLT')
              then left(code, 2) <> (case departement when 'SMR' then 'SM' when 'VAT' then 'VA' when 'LIE' then 'LI' else 'MT' end)
              else not public.est_pays_s4(departement) or public.pays_de(departement) <> left(code, 2) end;
  if v_n > 0 then raise exception '% commune(s) de la réserve dont le code et le département ne vont pas ensemble : rien n''a changé', v_n; end if;
  select count(*) into v_n from public.communes c join public.saison4_communes_attente a using (code) where c.departement is distinct from a.departement;
  if v_n > 0 then raise exception '% code(s) déjà présents avec un autre département : rien n''a changé', v_n; end if;
end $$;

-- 1. les communes entrent (les numéros sont posés juste après)
insert into public.communes (code, nom, departement, tier, population, rang, palier_total, latitude, longitude,
                             photo, photo_auteur, photo_licence, photo_source)
select code, nom, departement, tier, population, 0, 0, latitude, longitude,
       photo, photo_auteur, photo_licence, photo_source
  from public.saison4_communes_attente
on conflict (code) do nothing;

-- 2. les numéros, par pays et par rareté
with r as (
  select code,
         row_number() over (partition by left(code, 2), tier order by population desc nulls last, code) as rg,
         count(*) over (partition by left(code, 2), tier) as total
    from public.communes
   where public.est_pays_s4(departement))
update public.communes c set rang = r.rg, palier_total = r.total
  from r
 where r.code = c.code
   and (c.rang is distinct from r.rg or c.palier_total is distinct from r.total);

-- s4-3 : les micro-États sont numérotés chacun à part, comme Monaco (Vatican : légendaire n° 1 / 1)
with r as (
  select code,
         row_number() over (partition by departement, tier order by population desc nulls last, code) as rg,
         count(*) over (partition by departement, tier) as total
    from public.communes
   where departement in ('SMR', 'VAT', 'LIE', 'MLT'))
update public.communes c set rang = r.rg, palier_total = r.total
  from r
 where r.code = c.code
   and (c.rang is distinct from r.rg or c.palier_total is distinct from r.total);

-- 3. coefficients de population (s3-30)
do $$
begin
  if to_regprocedure('public.score_pop_calculer()') is not null then
    perform public.score_pop_calculer();
  end if;
end $$;

-- 4. le catalogue de la carte
select public.carte_catalogue_refaire();

-- 5. s3-95 : les prix des paquets de département
select public.paquet_departement_prix_maj();

-- s4-4 : les capitales comptent au classement des clans (2 000 points par capitale tenue, décidé le 03/12)
update public.config_jeu set valeur = (valeur::jsonb || '{"capitale_points": 2000}'::jsonb)::text where cle = 'clans_s3';

commit;

select (select count(*) from public.communes where public.est_pays_s4(departement))::integer as communes,
       (select string_agg(p || ' ' || n, ', ' order by p) from (select left(code, 2) as p, count(*) as n from public.communes where public.est_pays_s4(departement) group by 1) t) as par_pays,
       (select string_agg(departement || ' ' || n, ', ' order by departement) from (select departement, count(*) as n from public.communes where departement in ('SMR', 'VAT', 'LIE', 'MLT') group by 1) t) as micro_etats,
       (select count(*) from public.communes where (public.est_pays_s4(departement) or departement in ('SMR', 'VAT', 'LIE', 'MLT'))
           and (rang is null or rang = 0 or palier_total is null or rang > palier_total))::integer as numeros_faux,
       (select count(*) from public.communes where public.est_pays_s4(departement) <> (code ~ '^(IT|DE|NL|PT)[0-9]'))::integer as melanges,
       (select sum(total) from public.totaux_paliers()) = (select count(*) from public.communes where est_metropole(departement)) as france_a_part,
       (select nom || ' : ' || tier || ' n° ' || rang || ' / ' || palier_total from public.communes where code = 'IT058091') as rome,
       (select nom || ' : ' || tier || ' n° ' || rang || ' / ' || palier_total from public.communes where code = 'DE11000000') as berlin,
       (case when to_regclass('public.score_pop') is null then null
             else (select count(*) from public.score_pop where public.est_pays_s4(departement))::integer end) as departements_score;
