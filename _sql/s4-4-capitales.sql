-- s4-4 : saison 4, les capitales comptent au classement des clans (décidé le 03/12/2026).
--   Tant qu'un membre du clan tient la capitale, le clan gagne « capitale_points » au classement (réglage dans config_jeu 'clans_s3').
--   Paris n'est pas une commune du jeu (20 arrondissements) : la capitale est au clan dont les membres en tiennent au moins 11.
--   SANS EFFET tant que « capitale_points » n'est pas posé : il le sera le jour du lancement (2000).
--   capitales_clans()  : quelle capitale est à quel clan (interne)
--   capitales_etat()   : la même chose pour l'écran du jeu (joueur connecté)
--   clans_classement() : + capitale_points par capitale tenue
begin;

create or replace function public.capitales_clans()
 returns table(capitale text, code text, clan_id uuid)
 language sql stable security definer set search_path to 'public'
as $function$
  select x.nom, x.code, m.clan_id
    from (values ('Madrid', 'ES28079'), ('Berne', 'CH351'), ('Bruxelles', 'BE21004'), ('Luxembourg', 'LU0304'),
                 ('Rome', 'IT058091'), ('Berlin', 'DE11000000'), ('Amsterdam', 'NL0363'), ('Lisbonne', 'PT1106')) x(nom, code)
    join possessions p on p.commune_code = x.code
    join clan_membres m on m.joueur_id = p.joueur_id
  union all
  select 'Paris', '75', t.clan_id
    from (select m.clan_id, count(*) as n
            from possessions p join clan_membres m on m.joueur_id = p.joueur_id
           where p.commune_code like '751__' group by m.clan_id) t
   where t.n >= 11;
$function$;
revoke all on function public.capitales_clans() from public, anon, authenticated;

create or replace function public.capitales_etat()
 returns jsonb
 language plpgsql stable security definer set search_path to 'public'
as $function$
begin
  if auth.uid() is null then raise exception 'Non connecte'; end if;
  return jsonb_build_object(
    'points', coalesce(clan_cfg_n('capitale_points'), 0),
    'paris_min', 11,
    'capitales', coalesce((select jsonb_agg(jsonb_build_object('capitale', k.capitale, 'code', k.code, 'clan_id', k.clan_id,
                                                               'clan', c.nom, 'tag', c.tag, 'couleur', c.couleur) order by k.capitale)
                             from capitales_clans() k join clans c on c.id = k.clan_id), '[]'::jsonb));
end;
$function$;
revoke all on function public.capitales_etat() from public, anon;
grant execute on function public.capitales_etat() to authenticated;

do $$
declare d text;
begin
  select pg_get_functiondef('public.clans_classement()'::regprocedure) into d;
  if position('capitales_clans' in d) = 0 then
    d := replace(d, 'declare v_depuis date := quete_jour() - 6;',
                    'declare v_cap integer := coalesce(clan_cfg_n(''capitale_points''), 0);   -- s4-4' || E'\n  v_depuis date := quete_jour() - 6;');
    d := replace(d, '(select coalesce(sum(rg.points), 0) from rg where rg.clan_id = c.id and rg.r <= 5)::integer,',
                    '((select coalesce(sum(rg.points), 0) from rg where rg.clan_id = c.id and rg.r <= 5)' || E'\n            + v_cap * (select count(*) from capitales_clans() k where k.clan_id = c.id))::integer,   -- s4-4 : les capitales');
    if position('v_cap integer' in d) = 0 or position('v_cap * ' in d) = 0 then raise exception 'clans_classement : repères introuvables, rien n''a changé'; end if;
    execute d;
  end if;
end $$;

commit;
