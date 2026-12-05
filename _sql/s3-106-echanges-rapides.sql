-- s3-106 (5/12/2026) : la liste des communes des échanges de clan se charge vite.
-- Bug (Arkhannou, 5/12 8 h 13) : « les communes ne chargent pas bien », « Aucune commune. » côté « Tu donnes ».
-- Cause : clan_ech_communes appelait clan_ech_raison pour CHAQUE commune ; chaque appel parcourait tous les
-- échanges acceptés (2 370 au 5/12). 3 378 communes → 2,3 s par appel, et le jeu fait 5 appels en même temps
-- (un par tranche de codes) pour chaque côté de l'échange : sous la charge, l'appel dépassait les 8 s permis.
-- Correctif : les mêmes raisons, calculées en une seule requête. Le résultat est identique ligne à ligne
-- (vérifié sur les 8 membres du clan d'Arkhannou avant d'appliquer). clan_ech_raison reste, pour les autres usages.

create or replace function public.clan_ech_communes(p_joueur uuid)
 returns table(code text, nom text, departement text, tier text, raison text)
 language plpgsql stable security definer set search_path to 'public'
as $function$
declare v_uid uuid := auth.uid(); v_clan uuid;
  v_prise interval := make_interval(hours => coalesce(clan_cfg_n('ech_conquete_h'), 24)::integer);   -- s3-102
  v_repos interval := make_interval(hours => coalesce(clan_cfg_n('ech_repos_h'), 48)::integer);      -- s3-101
begin
  if v_uid is null then raise exception 'Non connecte'; end if;
  if p_joueur is distinct from v_uid then
    select m.clan_id into v_clan from clan_membres m where m.joueur_id = v_uid;
    if v_clan is null or not exists (select 1 from clan_membres m where m.joueur_id = p_joueur and m.clan_id = v_clan) then
      raise exception 'Ce joueur n''est pas dans ton clan.';
    end if;
  end if;
  return query
  with recents as (   -- les communes échangées il y a moins de v_repos, avec la date du dernier échange
    select x.c, max(x.le) as le
      from (select e.commune_proposant as c, e.repondu_le as le from clan_echanges e where e.etat = 'accepte' and e.repondu_le > now() - v_repos
            union all
            select e.commune_destinataire, e.repondu_le from clan_echanges e where e.etat = 'accepte' and e.repondu_le > now() - v_repos) x
     group by x.c),
  dernier as (        -- comme clan_ech_raison : la date du dernier échange accepté, même ancien
    select x.c, max(x.le) as le
      from (select e.commune_proposant as c, e.repondu_le as le from clan_echanges e where e.etat = 'accepte'
               and e.commune_proposant in (select r.c from recents r)
            union all
            select e.commune_destinataire, e.repondu_le from clan_echanges e where e.etat = 'accepte'
               and e.commune_destinataire in (select r.c from recents r)) x
     group by x.c)
  select c.code::text, c.nom::text, c.departement::text, c.tier::text,
         case when exists (select 1 from front_garnisons g where g.commune_code = p.commune_code) then 'en garnison'
              when p.conquise_le is not null and p.conquise_le > now() - v_prise then 'échangeable ' || clan_ech_dans(p.conquise_le + v_prise)
              when d.le is not null then 'échangeable ' || clan_ech_dans(d.le + v_repos)
         end
    from possessions p join communes c on c.code = p.commune_code
    left join dernier d on d.c = p.commune_code
   where p.joueur_id = p_joueur
   order by array_position(array['legendaire','epique','rare','peucommun','commun'], c.tier::text), c.nom;
end; $function$;
