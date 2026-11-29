-- s3-92 (idée de Panours, 28/11) : les échanges du Front pour les joueurs sans clan
--  - un joueur sans clan peut proposer un échange à n'importe quel autre joueur : sans clan, ou dans un clan depuis 48 h ;
--  - un membre de clan (depuis 48 h) peut aussi proposer un échange à un joueur sans clan ;
--  - un seul échange « sans clan » par jour et par joueur, remis à zéro à minuit (heure de Paris) ;
--  - mêmes garde-fous que les échanges entre clans : même rareté, compte de plus de 48 h côté sans clan,
--    pas de commune en garnison, prise depuis moins de 24 h ou échangée depuis moins de 48 h ;
--  - interrupteur : config_jeu 'clans_s3' -> ech_sans_clan (0 = fermé, 1 = ouvert).
-- clan_echanges : clan_id devient facultatif (null = le proposant n'a pas de clan), colonne solo.

alter table clan_echanges alter column clan_id drop not null;
alter table clan_echanges add column if not exists solo boolean not null default false;

update config_jeu set valeur = ((valeur::jsonb) || '{"ech_sans_clan": 0}'::jsonb)::text
 where cle = 'clans_s3' and not ((valeur::jsonb) ? 'ech_sans_clan');

create or replace function clan_ech_solo_ouvert() returns boolean
language sql stable security definer set search_path to 'public' as $$
  select coalesce(((select valeur from config_jeu where cle = 'clans_s3')::jsonb ->> 'ech_sans_clan')::int, 0) = 1;
$$;

-- p_joueur est-il sans clan (aucune ligne dans clan_membres) ?
create or replace function clan_ech_sans_clan(p_joueur uuid) returns boolean
language sql stable security definer set search_path to 'public' as $$
  select not exists (select 1 from clan_membres m where m.joueur_id = p_joueur);
$$;

-- p_joueur a-t-il déjà conclu aujourd'hui son échange sans clan ?
create or replace function clan_ech_solo_fait(p_joueur uuid) returns boolean
language sql stable security definer set search_path to 'public' as $$
  select exists (select 1 from clan_echanges e
                  where e.solo and e.etat = 'accepte' and p_joueur in (e.proposant, e.destinataire)
                    and e.repondu_le >= (quete_jour()::timestamp at time zone 'Europe/Paris'));
$$;

-- pourquoi p_joueur ne peut pas faire d'échange sans clan maintenant (null = il peut)
--  p_moi : true pour le joueur qui agit (« tu »), false pour l'autre (« ce joueur »)
create or replace function clan_ech_solo_raison(p_joueur uuid, p_moi boolean) returns text
language plpgsql stable security definer set search_path to 'public' as $$
declare d timestamptz; c timestamptz;
begin
  if clan_ech_sans_clan(p_joueur) then
    select created_at into c from joueurs where id = p_joueur;
    if c > now() - interval '48 hours' then
      return case when p_moi then 'Ton compte doit avoir 48 h pour échanger : possible ' else 'Le compte de ce joueur a moins de 48 h : échange possible ' end
             || clan_ech_dans(c + interval '48 hours') || '.';
    end if;
  else
    select m.depuis into d from clan_membres m where m.joueur_id = p_joueur;
    if d > now() - interval '48 hours' then
      return case when p_moi then 'Tu es arrivé dans ton clan il y a peu : échange possible ' else 'Ce joueur est arrivé dans son clan il y a peu : échange possible ' end
             || clan_ech_dans(d + interval '48 hours') || '.';
    end if;
  end if;
  if clan_ech_solo_fait(p_joueur) then
    return case when p_moi then 'Un échange sans clan par jour : déjà fait aujourd''hui, à nouveau possible '
                                || clan_ech_dans((quete_jour() + 1)::timestamp at time zone 'Europe/Paris') || '.'
                else 'Ce joueur a déjà fait son échange sans clan aujourd''hui.' end;
  end if;
  return null;
end; $$;

revoke all on function clan_ech_sans_clan(uuid) from public, anon, authenticated;
revoke all on function clan_ech_solo_fait(uuid) from public, anon, authenticated;
revoke all on function clan_ech_solo_raison(uuid, boolean) from public, anon, authenticated;

-- les échanges entre clans ne comptent pas les échanges sans clan
create or replace function clan_ech_inter_avec(p_joueur uuid, p_clan uuid) returns boolean
language sql stable security definer set search_path to 'public' as $$
  select exists (select 1 from clan_echanges e
                  where e.inter and not e.solo and e.etat = 'accepte' and p_joueur in (e.proposant, e.destinataire)
                    and e.repondu_le >= (quete_jour()::timestamp at time zone 'Europe/Paris')
                    and clan_ech_inter_autre(e, p_joueur) = p_clan);
$$;

---------- proposer un échange sans clan ----------
create or replace function clan_ech_solo_proposer(p_cible uuid, p_ma text, p_sa text) returns text
language plpgsql security definer set search_path to 'public' as $$
declare v_uid uuid := auth.uid(); t1 text; t2 text; r text;
begin
  if v_uid is null then raise exception 'Non connecte'; end if;
  if not saison2_active() then raise exception 'Les échanges arrivent avec la saison 2.'; end if;
  if not clan_ech_solo_ouvert() then raise exception 'Les échanges sans clan arrivent bientôt.'; end if;
  if p_cible is null or p_cible = v_uid then raise exception 'Choisis un autre joueur.'; end if;
  if not (clan_ech_sans_clan(v_uid) or clan_ech_sans_clan(p_cible)) then
    raise exception 'Vous êtes tous les deux dans un clan : passe par les échanges entre clans.';
  end if;
  r := clan_ech_solo_raison(v_uid, true);  if r is not null then raise exception '%', r; end if;
  r := clan_ech_solo_raison(p_cible, false); if r is not null then raise exception '%', r; end if;
  if (select count(*) from clan_echanges where proposant = v_uid and solo and etat = 'en_attente' and expire_le > now()) >= 2 then
    raise exception 'Tu as déjà 2 propositions sans clan en attente.';
  end if;
  if not exists (select 1 from possessions where commune_code = p_ma and joueur_id = v_uid) then
    raise exception 'Cette commune n''est pas à toi.';
  end if;
  if not exists (select 1 from possessions where commune_code = p_sa and joueur_id = p_cible) then
    raise exception 'Cette commune n''est plus à ce joueur.';
  end if;
  r := clan_ech_raison(p_ma, v_uid);
  if r is not null then raise exception 'Ta commune ne peut pas être échangée (%).', r; end if;
  r := clan_ech_raison(p_sa, p_cible);
  if r is not null then raise exception 'Sa commune ne peut pas être échangée (%).', r; end if;
  select tier into t1 from communes where code = p_ma;
  select tier into t2 from communes where code = p_sa;
  if t1 is distinct from t2 then raise exception 'Les deux communes doivent être de même rareté.'; end if;
  if exists (select 1 from clan_echanges where etat = 'en_attente' and expire_le > now()
              and proposant = v_uid and commune_proposant = p_ma and commune_destinataire = p_sa) then
    raise exception 'Tu as déjà proposé cet échange.';
  end if;
  insert into clan_echanges(clan_id, proposant, destinataire, commune_proposant, commune_destinataire, tier, inter, clan2, solo)
  values ((select clan_id from clan_membres where joueur_id = v_uid), v_uid, p_cible, p_ma, p_sa, t1, true,
          (select clan_id from clan_membres where joueur_id = p_cible), true);
  return 'Proposition envoyée';
end; $$;
revoke all on function clan_ech_solo_proposer(uuid, text, text) from public, anon;
grant execute on function clan_ech_solo_proposer(uuid, text, text) to authenticated;

---------- répondre : les échanges sans clan ont leurs propres vérifications ----------
do $do$
declare d text;
begin
  d := pg_get_functiondef('clan_ech_repondre(bigint,boolean)'::regprocedure);
  d := replace(d, $a$  if e.inter and (clan_ech_clan(v_uid) is null$a$,
$b$  -- s3-92 : échange sans clan (un des deux joueurs n'a pas de clan, un échange sans clan par jour chacun)
  if e.solo then
    if not clan_ech_solo_ouvert() then raise exception 'Les échanges sans clan sont fermés pour le moment.'; end if;
    if not (clan_ech_sans_clan(v_uid) or clan_ech_sans_clan(e.proposant)) then
      update clan_echanges set etat = 'annule', repondu_le = now() where id = p_id;
      raise exception 'Vous êtes maintenant tous les deux dans un clan : passez par les échanges entre clans.';
    end if;
    r := clan_ech_solo_raison(v_uid, true);
    if r is not null then raise exception '%', r; end if;
    r := clan_ech_solo_raison(e.proposant, false);
    if r is not null then
      update clan_echanges set etat = 'annule', repondu_le = now() where id = p_id;
      raise exception '%', r;
    end if;
  end if;
  if e.inter and not e.solo and (clan_ech_clan(v_uid) is null$b$);
  d := replace(d, $a$  if e.inter and clan_ech_inter_avec(v_uid, e.clan_id) then$a$,
                  $b$  if e.inter and not e.solo and clan_ech_inter_avec(v_uid, e.clan_id) then$b$);
  d := replace(d, $a$  if e.inter and clan_ech_inter_avec(e.proposant, clan_ech_clan(v_uid)) then$a$,
                  $b$  if e.inter and not e.solo and clan_ech_inter_avec(e.proposant, clan_ech_clan(v_uid)) then$b$);
  if position('if e.solo then' in d) = 0
     or position('if e.inter and not e.solo and (clan_ech_clan(v_uid) is null' in d) = 0
     or position('if e.inter and not e.solo and clan_ech_inter_avec(v_uid, e.clan_id)' in d) = 0
     or position('if e.inter and not e.solo and clan_ech_inter_avec(e.proposant, clan_ech_clan(v_uid))' in d) = 0 then
    raise exception 's3-92 : clan_ech_repondre mal modifiée';
  end if;
  execute d;
end $do$;

---------- mes communes : je peux toujours lire les miennes, même sans clan ----------
create or replace function clan_ech_communes(p_joueur uuid)
 returns table(code text, nom text, departement text, tier text, raison text)
 language plpgsql stable security definer set search_path to 'public' as $function$
declare v_uid uuid := auth.uid(); v_clan uuid;
begin
  if v_uid is null then raise exception 'Non connecte'; end if;
  if p_joueur is distinct from v_uid then   -- s3-92 : les siennes, sans condition de clan
    select m.clan_id into v_clan from clan_membres m where m.joueur_id = v_uid;
    if v_clan is null or not exists (select 1 from clan_membres m where m.joueur_id = p_joueur and m.clan_id = v_clan) then
      raise exception 'Ce joueur n''est pas dans ton clan.';
    end if;
  end if;
  return query
  select c.code::text, c.nom::text, c.departement::text, c.tier::text, clan_ech_raison(c.code, p_joueur)
    from possessions p join communes c on c.code = p.commune_code
   where p.joueur_id = p_joueur
   order by array_position(array['legendaire','epique','rare','peucommun','commun'], c.tier::text), c.nom;
end; $function$;

---------- l'état : les joueurs sans clan reçoivent aussi leurs propositions ----------
create or replace function clan_ech_etat() returns jsonb
language plpgsql security definer set search_path to 'public' as $function$
declare v_uid uuid := auth.uid(); v_clan uuid; v_depuis timestamptz; v_recus jsonb; v_envoyes jsonb; v_solo jsonb;
begin
  if v_uid is null then raise exception 'Non connecte'; end if;
  update clan_echanges set etat = 'expire', repondu_le = now() where etat = 'en_attente' and expire_le <= now();
  select m.clan_id, m.depuis into v_clan, v_depuis from clan_membres m where m.joueur_id = v_uid;
  v_recus := coalesce((select jsonb_agg(x order by x->>'cree_le' desc) from (
      select jsonb_build_object('id', e.id, 'pseudo', j.pseudo, 'cree_le', e.cree_le, 'expire_le', e.expire_le, 'tier', e.tier, 'inter', e.inter, 'solo', e.solo,
             'donne', jsonb_build_object('code', c1.code, 'nom', c1.nom, 'dept', c1.departement, 'tier', c1.tier),
             'recoit', jsonb_build_object('code', c2.code, 'nom', c2.nom, 'dept', c2.departement, 'tier', c2.tier)) x
        from clan_echanges e join joueurs j on j.id = e.proposant
        join communes c1 on c1.code = e.commune_destinataire join communes c2 on c2.code = e.commune_proposant
       where e.destinataire = v_uid and e.etat = 'en_attente') r), '[]'::jsonb);
  v_envoyes := coalesce((select jsonb_agg(x order by x->>'cree_le' desc) from (
      select jsonb_build_object('id', e.id, 'pseudo', j.pseudo, 'cree_le', e.cree_le, 'expire_le', e.expire_le, 'tier', e.tier, 'inter', e.inter, 'solo', e.solo,
             'donne', jsonb_build_object('code', c1.code, 'nom', c1.nom, 'dept', c1.departement, 'tier', c1.tier),
             'recoit', jsonb_build_object('code', c2.code, 'nom', c2.nom, 'dept', c2.departement, 'tier', c2.tier)) x
        from clan_echanges e join joueurs j on j.id = e.destinataire
        join communes c1 on c1.code = e.commune_proposant join communes c2 on c2.code = e.commune_destinataire
       where e.proposant = v_uid and e.etat = 'en_attente') r), '[]'::jsonb);
  v_solo := jsonb_build_object('ouvert', clan_ech_solo_ouvert(), 'fait', clan_ech_solo_fait(v_uid),
                               'raison', clan_ech_solo_raison(v_uid, true));
  if v_clan is null then
    return jsonb_build_object('clan', false, 'solo', v_solo, 'recus', v_recus, 'envoyes', v_envoyes,
                              'demain_le', (quete_jour() + 1)::timestamp at time zone 'Europe/Paris');
  end if;
  return jsonb_build_object(
    'clan', true, 'solo', v_solo,
    'pret_le', case when v_depuis > now() - interval '48 hours' then v_depuis + interval '48 hours' end,
    'faits', clan_ech_du_jour(v_uid), 'ecart_fait', clan_ech_ecart_fait(v_uid), 'max', clan_ech_max(), 'par_membre', true, 'inter_dispo_le', clan_ech_inter_dispo(v_uid),
    'inter_faits', coalesce((select jsonb_agg(distinct c.tag) from clan_echanges e join clans c on c.id = clan_ech_inter_autre(e, v_uid)
                             where e.inter and not e.solo and e.etat = 'accepte' and v_uid in (e.proposant, e.destinataire)
                               and e.repondu_le >= (quete_jour()::timestamp at time zone 'Europe/Paris')), '[]'::jsonb),   -- s3-81, s3-92
    'demain_le', (quete_jour() + 1)::timestamp at time zone 'Europe/Paris',
    'membres', coalesce((select jsonb_agg(jsonb_build_object('id', j.id, 'pseudo', j.pseudo, 'faits', clan_ech_du_jour_avec(v_uid, j.id), 'ecart_fait', clan_ech_ecart_fait(j.id),
                   'pret_le', case when m.depuis > now() - interval '48 hours' then m.depuis + interval '48 hours' end) order by j.pseudo)
                from clan_membres m join joueurs j on j.id = m.joueur_id
               where m.clan_id = v_clan and m.joueur_id <> v_uid), '[]'::jsonb),
    'recus', v_recus, 'envoyes', v_envoyes);
end; $function$;
