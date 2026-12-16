-- s4-17 : les paquets du soir (idée de Bonjean, « 15 boosters, distribués à partir de 21 h », ok de Nataël le 16/12).
-- Chaque soir, de 21 h à minuit (Paris), chaque joueur peut récupérer une fois 15 paquets du Front (75 cartes à tirer).
-- Réglages config_jeu › paquets_soir : actif (0 = éteint), debut, fin (heures de Paris), paquets.
-- Pas pour un compte bloqué par la réserve d'accueil ni quand le pot est vide (comme la case « Paquet Front » de la roue).
-- Rejouable.

begin;

insert into public.config_jeu (cle, valeur) values ('paquets_soir', '{"actif": 0, "debut": 21, "fin": 24, "paquets": 15}')
on conflict (cle) do nothing;

alter table public.joueurs add column if not exists paquets_soir_jour date;

create or replace function public.paquets_soir_cfg(p_cle text, p_defaut numeric) returns numeric
language sql stable security definer set search_path to 'public' as $f$
  select coalesce((select (valeur::jsonb ->> p_cle)::numeric from config_jeu where cle = 'paquets_soir'), p_defaut) $f$;

create or replace function public.paquets_soir_etat() returns jsonb
language plpgsql stable security definer set search_path to 'public' as $f$
declare v_uid uuid := auth.uid(); v_h numeric := extract(hour from now() at time zone 'Europe/Paris') + extract(minute from now() at time zone 'Europe/Paris') / 60.0;
  v_jour date := (now() at time zone 'Europe/Paris')::date; v_deb numeric := paquets_soir_cfg('debut', 21); v_fin numeric := paquets_soir_cfg('fin', 24);
  v_deja boolean;
begin
  if v_uid is null then raise exception 'Non connecté'; end if;
  select paquets_soir_jour is not distinct from v_jour into v_deja from joueurs where id = v_uid;
  return jsonb_build_object('actif', paquets_soir_cfg('actif', 0) >= 1, 'ouvert', v_h >= v_deb and v_h < v_fin, 'deja', coalesce(v_deja, false),
    'possible', roue_avec_paquets(v_uid), 'paquets', paquets_soir_cfg('paquets', 15)::integer, 'debut', v_deb::integer, 'fin', v_fin::integer,
    'ouvre_le', (v_jour + make_interval(hours => v_deb::integer))::timestamp at time zone 'Europe/Paris',
    'ferme_le', (v_jour + make_interval(mins => (v_fin * 60)::integer))::timestamp at time zone 'Europe/Paris');
end $f$;

create or replace function public.paquets_soir_recuperer() returns jsonb
language plpgsql security definer set search_path to 'public' as $f$
declare v_uid uuid := auth.uid(); e jsonb; v_n integer; v_t integer;
begin
  if v_uid is null then raise exception 'Non connecté'; end if;
  perform 1 from joueurs where id = v_uid for update;   -- deux clics en même temps : un seul compte
  e := paquets_soir_etat();
  if not (e ->> 'actif')::boolean then raise exception 'Les paquets du soir ne sont pas ouverts'; end if;
  if not (e ->> 'ouvert')::boolean then raise exception 'Les paquets du soir arrivent à % h', e ->> 'debut'; end if;
  if (e ->> 'deja')::boolean then raise exception 'Tu as déjà récupéré tes paquets du soir : à demain % h !', e ->> 'debut'; end if;
  if not (e ->> 'possible')::boolean then raise exception 'Pas de paquet possible pour toi en ce moment : la roue du Front t''attend'; end if;
  v_n := (e ->> 'paquets')::integer;
  update joueurs set tirages_restants = coalesce(tirages_restants, 0) + 5 * v_n, paquets_soir_jour = (now() at time zone 'Europe/Paris')::date
   where id = v_uid returning tirages_restants into v_t;
  return jsonb_build_object('paquets', v_n, 'tirages_restants', v_t);
end $f$;

revoke all on function public.paquets_soir_cfg(text, numeric) from public, anon, authenticated;
revoke all on function public.paquets_soir_etat() from public, anon;
revoke all on function public.paquets_soir_recuperer() from public, anon;
grant execute on function public.paquets_soir_etat() to authenticated;
grant execute on function public.paquets_soir_recuperer() to authenticated;

commit;

-- ALLUMER (avec le jeu) :
-- update config_jeu set valeur = jsonb_set(valeur::jsonb, '{actif}', '1')::text where cle = 'paquets_soir';
