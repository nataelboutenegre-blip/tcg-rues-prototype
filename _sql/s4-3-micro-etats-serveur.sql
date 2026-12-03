-- s4-3 : saison 4, les micro-États — Saint-Marin (SMR), Vatican (VAT), Liechtenstein (LIE), Malte (MLT).
-- Sans effet tant que leurs communes ne sont pas entrées (s4-2, le jour du lancement) : aucune commune ne porte ces « départements ».
--   est_micro_etat : + SMR, VAT, LIE, MLT (donc est_etranger et est_zone_front les reconnaissent)
--   pays_de        : Saint-Marin, Vatican et Malte dans le paquet Italie ; Liechtenstein dans le paquet Suisse
--   cdj_region     : régions « Saint-Marin », « Vatican », « Liechtenstein », « Malte »
-- Contrôle intégré : rien ne change pour les communes déjà en jeu ni pour la réserve, sinon tout est annulé.
begin;

create temp table s43_avant on commit drop as
select d.departement, public.pays_de(d.departement) as pays, public.cdj_region(d.departement) as region,
       public.est_etranger(d.departement) as etranger, public.est_zone_front(d.departement) as front
  from (select distinct departement from public.communes union select distinct departement from public.saison4_communes_attente) d;

create or replace function public.est_micro_etat(p_dep text)
 returns boolean language sql immutable parallel safe
as $function$
  -- s3-79 : Andorre (AND) et Monaco (MCO) ; s4-3 : Saint-Marin (SMR), Vatican (VAT), Liechtenstein (LIE), Malte (MLT)
  select coalesce(p_dep in ('AND', 'MCO', 'SMR', 'VAT', 'LIE', 'MLT'), false);
$function$;

create or replace function public.pays_de(p_dep text)
 returns text language sql immutable parallel safe
as $function$
  select case when est_canton(p_dep) or p_dep = 'LIE' then 'CH'   -- s4-3 : le Liechtenstein dans le paquet suisse
              when est_province_be(p_dep) then 'BE'
              when est_canton_lu(p_dep) then 'LU'
              when est_province_es(p_dep) or p_dep = 'AND' then 'ES'   -- s3-79 : l'Andorre dans le paquet espagnol
              when est_province_it(p_dep) or p_dep in ('SMR', 'VAT', 'MLT') then 'IT'   -- s4-3 : Saint-Marin, Vatican, Malte dans le paquet italien
              when est_region_de(p_dep) then 'DE'   -- s4-1
              when est_province_nl(p_dep) then 'NL'
              when est_district_pt(p_dep) then 'PT'
              else 'FR' end;   -- Monaco (MCO) : paquet français
$function$;

do $$
declare d text;
begin
  select pg_get_functiondef('public.cdj_region(text)'::regprocedure) into d;
  if position('''SMR''' in d) = 0 then
    d := replace(d, E'    when p_dep = ''AND'' then ''Andorre''',
           E'    when p_dep = ''SMR'' then ''Saint-Marin''   -- s4-3\n    when p_dep = ''VAT'' then ''Vatican''\n    when p_dep = ''LIE'' then ''Liechtenstein''\n    when p_dep = ''MLT'' then ''Malte''\n    when p_dep = ''AND'' then ''Andorre''');
    if position('''SMR''' in d) = 0 then raise exception 'cdj_region : repère introuvable, rien n''a changé'; end if;
    execute d;
  end if;
end $$;

do $$
declare v_n integer;
begin
  select count(*) into v_n from s43_avant a
   where a.pays is distinct from public.pays_de(a.departement) or a.region is distinct from public.cdj_region(a.departement)
      or a.etranger is distinct from public.est_etranger(a.departement) or a.front is distinct from public.est_zone_front(a.departement);
  if v_n > 0 then raise exception '% département(s) existant(s) changent de pays, de région ou de zone : rien n''a changé', v_n; end if;
  if not (public.est_micro_etat('SMR') and public.est_zone_front('MLT') and public.est_etranger('VAT')
          and public.pays_de('SMR') = 'IT' and public.pays_de('VAT') = 'IT' and public.pays_de('MLT') = 'IT' and public.pays_de('LIE') = 'CH'
          and public.cdj_region('LIE') = 'Liechtenstein' and public.cdj_region('MLT') = 'Malte' and public.cdj_region('AND') = 'Andorre'
          and public.pays_de('LLU') = 'LU' and public.pays_de('MCO') = 'FR') then
    raise exception 'Contrôle des micro-États raté : rien n''a changé';
  end if;
end $$;

commit;
