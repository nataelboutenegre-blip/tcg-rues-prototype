-- ===========================================================================
--  s4-14 — la clôture de la saison 3 et l'ouverture de la saison 4
--  (dimanche 13/12/2026, 10 h à Paris). Installe cloture_s3_s4 ; NE CLÔT RIEN.
--  Le jour J :
--    select * from public.cloture_s3_s4(false);   -- simulation, rien n'est écrit
--    select * from public.cloture_s3_s4(true);    -- pour de vrai
--  Ensuite, dans l'ordre : s4-2 (les pays), s4-7 (monuments), s4-6 et s4-9
--  (troupes, Port, relief), s4-11 (le pass), puis le patch du jour J.
--  Même déroulé que cloture_s2_s3 (s3-15), plus les sièges de la saison 3 :
--   1. les récompenses (recompenses_s3_attribuer, s4-13), AVANT la clôture :
--      elles lisent possessions, classement et Elo ;
--   2. les sièges en cours sont fermés (« cloture »), l'énergie en attente est
--      rendue à l'attaquant ;
--   3. la clôture (palmarès archivé, 5 communes gardées, absents sans favori,
--      Radar remis à zéro, Terra versée) ;
--   4. on rase tout : bâtiments, bombes en préparation, zones de bombe ;
--   5. Rafale et Plus ou moins à 1 000 ;
--   6. fin de la saison 4 : dimanche 10/01/2027 à 10 h (Paris), comme le pass ;
--   7. le classement est recalculé.
--  Les lingots repartent à 0 tout seuls (lingots_saison), les coffres de clan
--  aussi (clan_coffres.saison).
-- ===========================================================================

create or replace function public.cloture_s3_s4(p_confirmer boolean default false)
 returns table(etape text, valeur text)
 language plpgsql security definer set search_path to 'public'
as $function$
declare
  v_fin constant timestamptz := '2027-01-10 09:00:00+00';   -- 10 h à Paris
  v_bat integer; v_prep integer; v_bombes integer; v_rebel integer; v_sieges integer;
  v_rafale integer; v_pom integer; v_exclus text[] := exclus_classement_liste();
  x record;
begin
  if coalesce((select etat from saisons where id = 'saison-3'), '') not in ('en_cours', 'compte_a_rebours') then
    raise exception 'La saison 3 n''est pas en cours';
  end if;

  select count(*) into v_bat from batiments;
  select count(*) into v_prep from bombes_preparations where etat = 'en_cours';
  select count(*) into v_bombes from bombes where fin > now();
  select count(*) into v_rebel from rebellions where fin > now() and etouffee_le is null;
  select count(*) into v_sieges from front_sieges where fini_le is null;
  select count(*) into v_rafale from rafale_joueurs;
  select count(*) into v_pom from pom_joueurs;

  -- 1. les récompenses (avant la clôture)
  for x in select * from recompenses_s3_attribuer(p_confirmer) loop
    return query select 'récompenses · ' || x.etape, x.valeur;
  end loop;

  -- 2. les sièges en cours : fermés, énergie en attente rendue (avant la clôture, qui rend les communes au pot)
  if p_confirmer then
    perform siege_fermer(s.id, 'cloture') from front_sieges s where s.fini_le is null;
  end if;

  -- 3. la clôture
  for x in select * from cloturer_saison('saison-3', 'saison-4', 'Saison 4', p_confirmer, null, v_exclus, 101) loop
    return query select 'clôture · ' || x.etape, x.valeur;
  end loop;

  if p_confirmer then
    -- 4. on rase tout
    update bombes_preparations set etat = 'perdue', fini_le = now() where etat = 'en_cours';
    delete from batiments;
    update bombes set fin = now() where fin > now();
    update rebellions set fin = now() where fin > now() and etouffee_le is null;
    -- 5. Rafale et Plus ou moins à 1 000 (les lignes sont recréées au premier duel)
    delete from rafale_parties;
    delete from rafale_joueurs;
    delete from pom_duels;
    delete from pom_joueurs;
    -- 6. la date de fin de la saison 4
    update saisons set fin_prevue = v_fin where id = 'saison-4';
    -- 7. le classement
    perform classement_cache_maj();
  end if;

  return query select 'sièges en cours fermés', v_sieges::text
    union all select 'bâtiments rasés', v_bat::text
    union all select 'bombes en préparation perdues', v_prep::text
    union all select 'zones de bombe terminées', v_bombes::text
    union all select 'rébellions terminées', v_rebel::text
    union all select 'Rafale : joueurs remis à 1 000', v_rafale::text
    union all select 'Plus ou moins : joueurs remis à 1 000', v_pom::text
    union all select 'fin de la saison 4', to_char(v_fin at time zone 'Europe/Paris', 'DD/MM/YYYY HH24:MI') || ' (Paris)'
    union all select case when p_confirmer then 'FAIT' else 'SIMULATION' end,
                     case when p_confirmer then 'saison 4 ouverte · ensuite : s4-2, s4-7, s4-6, s4-9, s4-11, patch du jour J'
                          else 'rien n''a été modifié · pour agir : cloture_s3_s4(true)' end;
end;
$function$;

revoke all on function public.cloture_s3_s4(boolean) from public, anon, authenticated;

-- contrôle : la simulation, rien n'est écrit
select * from public.cloture_s3_s4(false);
