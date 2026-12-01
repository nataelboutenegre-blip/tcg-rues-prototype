-- s4-1 (01/12/2026) : l'Italie, l'Allemagne, les Pays-Bas et le Portugal côté serveur (saison 4),
-- sans rien changer tant que leurs communes ne sont pas entrées (comme s3-79 pour l'Espagne).
-- Décisions de Nataël (01/12) : les quatre pays tous d'un coup au lancement de la saison 4 ; Açores et Madère en encart.
-- « Départements » : Italie = 110 provinces I + sigle (IRM) ; Allemagne = 35 régions NUTS 2 D + 2 car. (D21, DA1 ; Berlin,
-- Hambourg et Brême rattachées à leurs voisines) ; Pays-Bas = 12 provinces N + 2 lettres (NNH) ; Portugal = 18 districts
-- P01…P18, Açores P20, Madère P30. Régions : régions italiennes, Länder, 4 parties des Pays-Bas, 5 groupes de districts + îles.
-- pays_de : IT, DE, NL, PT (paquets Terra de ces pays). est_etranger vrai : ni paquets de département… comme l'Espagne.
-- Plus la réserve saison4_communes_attente (remplie par Claude ; photos par _donnees/photos-saison4.py).
-- Généré par Claude depuis _donnees/<pays>/jeu/communes-<pays>.csv.

begin;

create or replace function pg_temp.retoucher_tout(p_sig text, p_ancien text, p_nouveau text, p_n integer)
returns void language plpgsql as $f$
declare d text; n integer;
begin
  d := pg_get_functiondef(p_sig::regprocedure);
  n := (length(d) - length(replace(d, p_ancien, ''))) / length(p_ancien);
  if n = 0 and position(p_nouveau in d) > 0 then return; end if;   -- déjà fait
  if n <> p_n then raise exception 's4-1 : % : « % » trouvé % fois (attendu %)', p_sig, left(p_ancien, 70), n, p_n; end if;
  execute replace(d, p_ancien, p_nouveau);
end $f$;

create or replace function public.est_province_it(p_dep text)
returns boolean language sql immutable parallel safe as $$
  -- s4-1 : province italienne
  select coalesce(p_dep in ('IAG', 'IAL', 'IAN', 'IAO', 'IAP', 'IAQ', 'IAR', 'IAT', 'IAV', 'IBA', 'IBG', 'IBI', 'IBL', 'IBN', 'IBO', 'IBR', 'IBS', 'IBT', 'IBZ', 'ICA', 'ICB', 'ICE', 'ICH', 'ICI', 'ICL', 'ICN', 'ICO', 'ICR', 'ICS', 'ICT', 'ICZ', 'IEN', 'IFC', 'IFE', 'IFG', 'IFI', 'IFM', 'IFR', 'IGE', 'IGO', 'IGR', 'IIM', 'IIS', 'IKR', 'ILC', 'ILE', 'ILI', 'ILO', 'ILT', 'ILU', 'IMB', 'IMC', 'IME', 'IMI', 'IMN', 'IMO', 'IMS', 'IMT', 'INA', 'INO', 'INU', 'IOG', 'IOR', 'IOT', 'IPA', 'IPC', 'IPD', 'IPE', 'IPG', 'IPI', 'IPN', 'IPO', 'IPR', 'IPT', 'IPU', 'IPV', 'IPZ', 'IRA', 'IRC', 'IRE', 'IRG', 'IRI', 'IRM', 'IRN', 'IRO', 'ISA', 'ISI', 'ISO', 'ISP', 'ISR', 'ISS', 'ISV', 'ITA', 'ITE', 'ITN', 'ITO', 'ITP', 'ITR', 'ITS', 'ITV', 'IUD', 'IVA', 'IVB', 'IVC', 'IVE', 'IVI', 'IVR', 'IVS', 'IVT', 'IVV'), false);
$$;
create or replace function public.est_region_de(p_dep text)
returns boolean language sql immutable parallel safe as $$
  -- s4-1 : région allemande (NUTS 2)
  select coalesce(p_dep in ('D11', 'D12', 'D13', 'D14', 'D21', 'D22', 'D23', 'D24', 'D25', 'D26', 'D27', 'D40', 'D71', 'D72', 'D73', 'D80', 'D91', 'D92', 'D93', 'D94', 'DA1', 'DA2', 'DA3', 'DA4', 'DA5', 'DB1', 'DB2', 'DB3', 'DC0', 'DD2', 'DD4', 'DD5', 'DE0', 'DF0', 'DG0'), false);
$$;
create or replace function public.est_province_nl(p_dep text)
returns boolean language sql immutable parallel safe as $$
  -- s4-1 : province néerlandaise
  select coalesce(p_dep in ('NDR', 'NFL', 'NFR', 'NGE', 'NGR', 'NLI', 'NNB', 'NNH', 'NOV', 'NUT', 'NZE', 'NZH'), false);
$$;
create or replace function public.est_district_pt(p_dep text)
returns boolean language sql immutable parallel safe as $$
  -- s4-1 : district portugais (P20 Açores, P30 Madère)
  select coalesce(p_dep in ('P01', 'P02', 'P03', 'P04', 'P05', 'P06', 'P07', 'P08', 'P09', 'P10', 'P11', 'P12', 'P13', 'P14', 'P15', 'P16', 'P17', 'P18', 'P20', 'P30'), false);
$$;
create or replace function public.est_pays_s4(p_dep text)
returns boolean language sql immutable parallel safe as $$
  select est_province_it(p_dep) or est_region_de(p_dep) or est_province_nl(p_dep) or est_district_pt(p_dep);
$$;
create or replace function public.est_etranger(p_dep text)
returns boolean language sql immutable parallel safe as $$
  select est_canton(p_dep) or est_province_be(p_dep) or est_canton_lu(p_dep) or est_province_es(p_dep) or est_micro_etat(p_dep)
      or est_pays_s4(p_dep);   -- s4-1
$$;
create or replace function public.pays_de(p_dep text)
returns text language sql immutable parallel safe as $$
  select case when est_canton(p_dep) then 'CH' when est_province_be(p_dep) then 'BE'
              when est_canton_lu(p_dep) then 'LU'
              when est_province_es(p_dep) or p_dep = 'AND' then 'ES'   -- s3-79 : l'Andorre dans le paquet espagnol
              when est_province_it(p_dep) then 'IT' when est_region_de(p_dep) then 'DE'   -- s4-1
              when est_province_nl(p_dep) then 'NL' when est_district_pt(p_dep) then 'PT'
              else 'FR' end;   -- Monaco (MCO) : paquet français
$$;
create or replace function public.est_zone_front(p_dep text)
returns boolean language sql immutable parallel safe as $$
  -- là où se joue le Front « de la carte » : métropole, Suisse, Belgique, Luxembourg, Espagne (Canaries comprises),
  -- Andorre, Monaco, et (s4-1) Italie, Allemagne, Pays-Bas, Portugal (Açores et Madère comprises) ; pas l'outre-mer français
  select est_metropole(p_dep) or est_canton(p_dep) or est_province_be(p_dep) or est_canton_lu(p_dep)
      or est_province_es(p_dep) or est_micro_etat(p_dep) or est_pays_s4(p_dep);
$$;

select pg_temp.retoucher_tout('public.cdj_region(text)',
  $a$    when p_dep = 'AND' then 'Andorre'   -- s3-79$a$,
  $b$    when p_dep in ('IAQ','ICH','IPE','ITE') then 'Abruzzes'
    when p_dep in ('IMT','IPZ') then 'Basilicate'
    when p_dep in ('ICS','ICZ','IKR','IRC','IVV') then 'Calabre'
    when p_dep in ('IAV','IBN','ICE','INA','ISA') then 'Campanie'
    when p_dep in ('IGO','IPN','ITS','IUD') then 'Frioul-Vénétie julienne'
    when p_dep in ('IFR','ILT','IRI','IRM','IVT') then 'Latium'
    when p_dep in ('IGE','IIM','ISP','ISV') then 'Ligurie'
    when p_dep in ('IBG','IBS','ICO','ICR','ILC','ILO','IMB','IMI','IMN','IPV','ISO','IVA') then 'Lombardie'
    when p_dep in ('IAN','IAP','IFM','IMC','IPU') then 'Marches'
    when p_dep in ('ICB','IIS') then 'Molise'
    when p_dep in ('IPG','ITR') then 'Ombrie'
    when p_dep in ('IAL','IAT','IBI','ICN','INO','ITO','IVB','IVC') then 'Piémont'
    when p_dep in ('IBA','IBR','IBT','IFG','ILE','ITA') then 'Pouilles'
    when p_dep in ('ICA','ICI','INU','IOG','IOR','IOT','ISS','IVS') then 'Sardaigne'
    when p_dep in ('IAG','ICL','ICT','IEN','IME','IPA','IRG','ISR','ITP') then 'Sicile'
    when p_dep in ('IAR','IFI','IGR','ILI','ILU','IMS','IPI','IPO','IPT','ISI') then 'Toscane'
    when p_dep in ('IBZ','ITN') then 'Trentin-Haut-Adige'
    when p_dep in ('IAO') then 'Vallée d''Aoste'
    when p_dep in ('IBL','IPD','IRO','ITV','IVE','IVI','IVR') then 'Vénétie'
    when p_dep in ('IBO','IFC','IFE','IMO','IPC','IPR','IRA','IRE','IRN') then 'Émilie-Romagne'
    when p_dep in ('D11','D12','D13','D14') then 'Bade-Wurtemberg'
    when p_dep in ('D91','D92','D93','D94') then 'Basse-Saxe'
    when p_dep in ('D21','D22','D23','D24','D25','D26','D27') then 'Bavière'
    when p_dep in ('D40') then 'Brandebourg'
    when p_dep in ('D71','D72','D73') then 'Hesse'
    when p_dep in ('D80') then 'Mecklembourg-Poméranie-Occidentale'
    when p_dep in ('DB1','DB2','DB3') then 'Rhénanie-Palatinat'
    when p_dep in ('DA1','DA2','DA3','DA4','DA5') then 'Rhénanie-du-Nord-Westphalie'
    when p_dep in ('DC0') then 'Sarre'
    when p_dep in ('DD2','DD4','DD5') then 'Saxe'
    when p_dep in ('DE0') then 'Saxe-Anhalt'
    when p_dep in ('DF0') then 'Schleswig-Holstein'
    when p_dep in ('DG0') then 'Thuringe'
    when p_dep in ('NFL','NGE','NOV') then 'Pays-Bas de l''Est'
    when p_dep in ('NNH','NUT','NZE','NZH') then 'Pays-Bas de l''Ouest'
    when p_dep in ('NDR','NFR','NGR') then 'Pays-Bas du Nord'
    when p_dep in ('NLI','NNB') then 'Pays-Bas du Sud'
    when p_dep in ('P02','P07','P12') then 'Alentejo'
    when p_dep in ('P08') then 'Algarve'
    when p_dep in ('P20') then 'Açores'
    when p_dep in ('P01','P05','P06','P09','P10','P18') then 'Centre du Portugal'
    when p_dep in ('P11','P14','P15') then 'Lisbonne et vallée du Tage'
    when p_dep in ('P30') then 'Madère'
    when p_dep in ('P03','P04','P13','P16','P17') then 'Nord du Portugal'   -- s4-1
    when p_dep = 'AND' then 'Andorre'   -- s3-79$b$, 1);

-- les paquets Terra : 'IT', 'DE', 'NL', 'PT' comme 'ES'
select pg_temp.retoucher_tout('public.terra_ouvrir_paquet(boolean, text)',
  $a$if v_pays not in ('FR', 'CH', 'BE', 'LU', 'ES') then$a$, $b$if v_pays not in ('FR', 'CH', 'BE', 'LU', 'ES', 'IT', 'DE', 'NL', 'PT') then$b$, 1);
select pg_temp.retoucher_tout('public.terra_ouvrir_paquet(boolean, text)',
  $a$when 'ES' then 'Le paquet espagnol n''est pas encore ouvert'$a$,
  $b$when 'ES' then 'Le paquet espagnol n''est pas encore ouvert' when 'IT' then 'Le paquet italien n''est pas encore ouvert' when 'DE' then 'Le paquet allemand n''est pas encore ouvert' when 'NL' then 'Le paquet néerlandais n''est pas encore ouvert' when 'PT' then 'Le paquet portugais n''est pas encore ouvert'$b$, 1);
select pg_temp.retoucher_tout('public.terra_ouvrir_tout(text)',
  $a$if v_pays not in ('FR', 'CH', 'BE', 'LU', 'ES') then$a$, $b$if v_pays not in ('FR', 'CH', 'BE', 'LU', 'ES', 'IT', 'DE', 'NL', 'PT') then$b$, 1);

-- la réserve : 19 297 communes (Italie 7 896, Allemagne 10 751, Pays-Bas 342, Portugal 308)
create table if not exists public.saison4_communes_attente (
  code text primary key,
  nom text not null,
  departement text not null,
  population integer not null,
  latitude numeric not null,
  longitude numeric not null,
  tier text not null,
  rang_pays integer,
  nom_officiel text,
  wikidata text,
  photo_fichier text,   -- le fichier Commons choisi (photos-saison4.py le télécharge)
  photo text, photo_auteur text, photo_licence text, photo_source text);
alter table public.saison4_communes_attente enable row level security;
revoke all on public.saison4_communes_attente from anon, authenticated;

commit;

-- Contrôle : 0 commune de ces pays · régions · pays · rien de changé pour les autres
select (select count(*) from communes where est_pays_s4(departement)) as communes_s4,
       cdj_region('IRM') || ' / ' || cdj_region('D21') || ' / ' || cdj_region('NNH') || ' / ' || cdj_region('P20') as regions,
       pays_de('IMI') || pays_de('D40') || pays_de('DA2') || pays_de('NZH') || pays_de('P11') || pays_de('E08') || pays_de('MCO') || pays_de('16') as pays,
       not est_pays_s4('NE') and not est_pays_s4('16') and not est_pays_s4('E28') and est_pays_s4('IMI') and est_pays_s4('P30') as codes_ok,
       (select count(*) from communes where est_zone_front(departement)) =
         (select count(*) from communes where est_metropole(departement) or est_etranger(departement)) as meme_total,
       (select count(*) from saison4_communes_attente) as reserve;
