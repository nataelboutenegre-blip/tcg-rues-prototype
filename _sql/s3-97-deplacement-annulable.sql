-- s3-97 (30/11/2026) : un déplacement de bâtiment s'annule pendant 10 minutes (décision de Nataël, demande d'Arkhannou)
-- Fonderie, Forteresse, Banque, Artillerie : le bâtiment revient à sa place, prêt, et les lingots du déplacement sont rendus.
-- Réglage : batiments.deplacer_annuler_min (10 si absent).

alter table public.batiments add column if not exists deplacee_depuis text;

-- l'ancienne commune est notée au moment du déplacement, sans toucher aux 4 fonctions de déplacement
create or replace function public.batiments_noter_depart() returns trigger
language plpgsql set search_path = public as $$
begin
  if new.deplacee_le is not null and new.deplacee_le is distinct from old.deplacee_le
     and new.commune_code is distinct from old.commune_code then
    new.deplacee_depuis := old.commune_code;
  end if;
  return new;
end $$;
drop trigger if exists batiments_noter_depart on public.batiments;
create trigger batiments_noter_depart before update of commune_code, deplacee_le on public.batiments
  for each row execute function public.batiments_noter_depart();

create or replace function public.batiment_deplacement_annulable(b batiments) returns timestamptz
language sql stable set search_path = public as $$
  select case when b.deplacee_depuis is not null and b.deplacee_le is not null and b.pret_le > now()
               and b.deplacee_le + make_interval(mins => coalesce(batiment_reglage('deplacer_annuler_min'), 10)::int) > now()
              then b.deplacee_le + make_interval(mins => coalesce(batiment_reglage('deplacer_annuler_min'), 10)::int) end;
$$;

create or replace function public.batiment_deplacement_annuler(p_code text, p_type text) returns jsonb
language plpgsql security definer set search_path = public as $$
declare v_uid uuid := auth.uid(); b batiments%rowtype; v_prix numeric;
begin
  if v_uid is null then raise exception 'Non connecte'; end if;
  perform 1 from joueurs where id = v_uid for update;   -- deux clics ne remboursent pas deux fois
  select * into b from batiments where joueur_id = v_uid and type = p_type and commune_code = p_code;
  if b.id is null then raise exception 'Ce bâtiment n''existe pas (ou plus)'; end if;
  if p_type not in ('fonderie', 'forteresse', 'banque', 'artillerie') or b.deplacee_depuis is null or b.pret_le <= now() then
    raise exception 'Ce bâtiment n''est pas en train de se déplacer';
  end if;
  if batiment_deplacement_annulable(b) is null then
    raise exception 'Trop tard : un déplacement ne s''annule que pendant % minutes', coalesce(batiment_reglage('deplacer_annuler_min'), 10)::int;
  end if;
  if not exists (select 1 from possessions p where p.commune_code = b.deplacee_depuis and p.joueur_id = v_uid) then
    raise exception 'Ton ancienne commune n''est plus à toi : le bâtiment ne peut pas y revenir';
  end if;
  if exists (select 1 from batiments x where x.commune_code = b.deplacee_depuis and x.type = p_type and x.id <> b.id) then
    raise exception 'Il y a déjà un bâtiment de ce type sur ton ancienne commune';
  end if;
  v_prix := coalesce(batiment_reglage(p_type || '_deplacer_prix'), 10);
  perform lingots_figer(v_uid);
  update batiments set commune_code = b.deplacee_depuis, pret_le = now(), deplacee_le = null, deplacee_depuis = null where id = b.id;
  if v_prix > 0 then update joueurs set lingots = lingots + v_prix, lingots_maj = now() where id = v_uid; end if;
  return mes_batiments();
end $$;

-- le jeu reçoit l'heure limite (mes_batiments : Fonderies, Forteresses, Banque ; artillerie_infos)
do $do$
declare f text; d text; a text := '''deplacee'', b.deplacee_le is not null and b.pret_le > now()';
begin
  foreach f in array array['public.mes_batiments()', 'public.artillerie_infos(uuid)'] loop
    begin d := pg_get_functiondef(f::regprocedure); exception when others then continue; end;
    if position('annulable_jusqua' in d) = 0 then
      execute replace(d, a, a || ', ''annulable_jusqua'', batiment_deplacement_annulable(b)');
    end if;
  end loop;
end $do$;
