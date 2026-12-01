-- s3-100 (01/12/2026) : le Radar se déplace, comme l'Artillerie (décision de Nataël, « ok vasy pour le déplacer »)
-- 10 lingots, 6 h de chantier sans effet, annulable 10 min (s3-97). Ce qu'il avait repéré est oublié : il repère de nouveau à sa nouvelle place.
update config_jeu set valeur = ((valeur::jsonb) || '{"radar_deplacer_prix": 10}')::text where cle = 'batiments';

create or replace function public.radar_deplacer(p_vers text)
returns jsonb language plpgsql security definer set search_path = public as $$
declare
  v_uid uuid := auth.uid();
  b record;
  v numeric;
  v_prix numeric := coalesce(batiment_reglage('radar_deplacer_prix'), 10);
begin
  if v_uid is null then raise exception 'Non connecte'; end if;
  if coalesce(batiment_reglage('radars_ouverts'), 0) < 1 then raise exception 'Le Radar n''est pas encore ouvert'; end if;
  perform 1 from joueurs where id = v_uid for update;   -- deux clics ne paient pas deux fois
  select * into b from batiments where joueur_id = v_uid and type = 'radar' for update;
  if b.id is null then raise exception 'Tu n''as pas de Radar'; end if;
  if b.pret_le > now() then raise exception 'Ton Radar est encore en chantier : attends qu''il soit prêt pour le déplacer'; end if;
  if b.commune_code = p_vers then raise exception 'Ton Radar est déjà ici'; end if;
  if not exists (select 1 from possessions p where p.commune_code = p_vers and p.joueur_id = v_uid) then
    raise exception 'Cette commune ne t''appartient pas';
  end if;
  if exists (select 1 from batiments x where x.commune_code = p_vers and x.type = 'radar') then
    raise exception 'Il y a déjà un Radar ici';
  end if;
  v := lingots_figer(v_uid);
  if v < v_prix then raise exception 'Il te faut % lingots (tu en as %)', v_prix::integer, floor(v)::integer; end if;
  update batiments
     set commune_code = p_vers,
         pret_le = now() + make_interval(hours => batiment_reglage('construction_h')::integer),
         deplacee_le = now()
   where id = b.id;
  delete from radar_reperages where radar_id = b.id;   -- il ne voit plus rien pendant le chantier
  if v_prix > 0 then update joueurs set lingots = lingots - v_prix where id = v_uid; end if;
  return mes_batiments();
end $$;
revoke all on function public.radar_deplacer(text) from public, anon;
grant execute on function public.radar_deplacer(text) to authenticated;

do $do$
declare d text;
begin
  -- l'annulation du déplacement (s3-97) accepte le Radar
  d := pg_get_functiondef('public.batiment_deplacement_annuler(text,text)'::regprocedure);
  if position('''artillerie'', ''radar'')' in d) = 0 then
    execute replace(d, $q$('fonderie', 'forteresse', 'banque', 'artillerie')$q$, $q$('fonderie', 'forteresse', 'banque', 'artillerie', 'radar')$q$);
  end if;
  -- la fiche du Radar dit qu'il est en route, et jusqu'à quand le déplacement s'annule
  d := pg_get_functiondef('public.radar_infos(uuid)'::regprocedure);
  if position('''deplacee''' in d) = 0 then
    execute replace(d, $q$'pret_le', r.pret_le, 'pret', r.pret_le <= now(),$q$,
      $q$'pret_le', r.pret_le, 'pret', r.pret_le <= now(), 'deplacee', r.deplacee_le is not null and r.pret_le > now(), 'annulable_jusqua', batiment_deplacement_annulable(r),$q$);
  end if;
end $do$;
