-- s4-16 : trois suggestions des joueurs (forum Discord du 14/12), « ok vas-y pour 3, 1 et 4 » (Nataël, 14/12 à 14 h 56).
--  1. Roue du Front : la case « Paquet Terra » devient « Paquet Front » (Bonjean). La case donne 5 tirages (un paquet à ouvrir dans Tirage).
--     Sans paquets possibles (pot vide, réserve d'accueil), elle donne un paquet Terra comme avant.
--     La case elle-même ne change qu'avec la ligne « BASCULE 1 » en bas, en même temps que le jeu (sinon l'ancien jeu l'affiche mal).
--  4. Coffre du clan : des intérêts chaque nuit (Arkhannou), réglage clans_s3 › coffre_interet (0 = éteint), plafonnés au maximum du coffre.
--     Allumé seulement avec la ligne « BASCULE 4 », en même temps que le jeu.
--  (3. Les quêtes Terra réclamées toutes seules : côté jeu seulement, patch608.)
-- Rejouable. Les tours de roue ne s'achètent pas (seule roue_front_tourner touche aux jetons de la roue) : pas de commune contre de l'argent.

begin;

-- 1. la roue
alter table public.roue_front_tours add column if not exists paquet integer not null default 0;

do $r$
declare d text;
begin
  d := pg_get_functiondef('public.roue_front_tourner'::regproc);
  if position('s4-16' in d) = 0 then
    if position('v_repli  integer := 0;        -- s3-24 : leurs TerraPoints' in d) = 0
       or position('  /* paquet Terra : un jeton de plus' in d) = 0
       or position('insert into roue_front_tours (joueur_id, jour, case_id, energie, lingots, terra, tp, offert, soir)' in d) = 0
       or position('values (v_uid, v_jour, coalesce(v_case->>''id'', ''?''), v_e_reel, v_l_reel, v_t, v_tp + v_repli, v_off or v_mode <> ''jeton'', v_mode = ''soir'');' in d) = 0
       or position('''terra'',         v_t,' in d) = 0 then
      raise exception 'roue_front_tourner : repère introuvable';
    end if;
    d := replace(d, 'v_repli  integer := 0;        -- s3-24 : leurs TerraPoints',
      'v_repli  integer := 0;        -- s3-24 : leurs TerraPoints' || E'\n  v_p      integer := 0;        -- s4-16 : paquets du Front');
    d := replace(d, '  /* paquet Terra : un jeton de plus',
      E'  /* s4-16 : paquet du Front, 5 tirages par paquet ; sans paquet possible, un paquet Terra à la place */\n'
      || E'  v_p := greatest(0, coalesce((v_case->>''paquet'')::int, 0));\n'
      || E'  if v_p > 0 and not roue_avec_paquets(v_uid) then v_t := v_t + v_p; v_p := 0; end if;\n'
      || E'  if v_p > 0 then update joueurs set tirages_restants = coalesce(tirages_restants, 0) + 5 * v_p where id = v_uid; end if;\n\n'
      || '  /* paquet Terra : un jeton de plus');
    d := replace(d, 'insert into roue_front_tours (joueur_id, jour, case_id, energie, lingots, terra, tp, offert, soir)',
                    'insert into roue_front_tours (joueur_id, jour, case_id, energie, lingots, terra, tp, offert, soir, paquet)');
    d := replace(d, 'values (v_uid, v_jour, coalesce(v_case->>''id'', ''?''), v_e_reel, v_l_reel, v_t, v_tp + v_repli, v_off or v_mode <> ''jeton'', v_mode = ''soir'');',
                    'values (v_uid, v_jour, coalesce(v_case->>''id'', ''?''), v_e_reel, v_l_reel, v_t, v_tp + v_repli, v_off or v_mode <> ''jeton'', v_mode = ''soir'', v_p);   -- s4-16');
    d := replace(d, '''terra'',         v_t,', '''terra'',         v_t,' || E'\n    ''paquet'',        v_p,   -- s4-16');
    execute d;
  end if;
end $r$;

-- 4. le coffre du clan
alter table public.clan_coffre_journal drop constraint if exists clan_coffre_journal_sens_check;
alter table public.clan_coffre_journal add constraint clan_coffre_journal_sens_check check (sens = any (array['depot', 'retrait', 'blocage', 'deblocage', 'interets']));
update public.config_jeu set valeur = (valeur::jsonb || '{"coffre_interet": 0}'::jsonb)::text where cle = 'clans_s3' and not (valeur::jsonb ? 'coffre_interet');

create or replace function public.clan_coffre_interets() returns integer
language plpgsql security definer set search_path to 'public' as $f$
-- s4-16 : chaque nuit, + coffre_interet (arrondi en dessous) sur chaque coffre de la saison, sans dépasser coffre_max
declare v_t numeric := coffre_n('coffre_interet', 0); v_max integer := coffre_n('coffre_max', 150)::integer; r record; v_g integer; n integer := 0;
begin
  if v_t <= 0 or coffre_n('coffre', 0) <> 1 then return 0; end if;
  for r in select clan_id, contenu from clan_coffres where saison = saison_en_cours_id() and contenu > 0 and contenu < v_max for update loop
    v_g := least(v_max - r.contenu, floor(r.contenu * v_t)::integer);
    if v_g > 0 then
      update clan_coffres set contenu = contenu + v_g, maj = now() where clan_id = r.clan_id;
      insert into clan_coffre_journal (clan_id, joueur_id, sens, lingots) values (r.clan_id, null, 'interets', v_g);
      n := n + 1;
    end if;
  end loop;
  return n;
end $f$;
revoke all on function public.clan_coffre_interets() from public, anon, authenticated;

-- la passe de nuit des banques (cron « banque-interets », 3 h 20) fait aussi les coffres, une fois par jour comme elle
do $b$
declare d text;
begin
  d := pg_get_functiondef('public.banque_interets'::regproc);
  if position('clan_coffre_interets' in d) = 0 then
    if position('get diagnostics n = row_count;' in d) = 0 then raise exception 'banque_interets : repère introuvable'; end if;
    d := replace(d, 'get diagnostics n = row_count;', 'get diagnostics n = row_count;' || E'\n  perform clan_coffre_interets();   -- s4-16');
    execute d;
  end if;
end $b$;

-- l'état du coffre dit le taux (le jeu l'affiche)
do $e$
declare d text;
begin
  d := pg_get_functiondef('public.clan_coffre_etat'::regproc);
  if position('s4-16' in d) = 0 then
    if position('''anciennete_h'', v_anc::integer,' in d) = 0 then raise exception 'clan_coffre_etat : repère introuvable'; end if;
    d := replace(d, '''anciennete_h'', v_anc::integer,', '''anciennete_h'', v_anc::integer, ''interet'', coffre_n(''coffre_interet'', 0),   /* s4-16 */');
    execute d;
  end if;
end $e$;

commit;

-- BASCULE 1 (avec le jeu) : la case « Paquet Terra » devient « Paquet Front », même poids
-- update config_jeu set valeur = jsonb_set(valeur::jsonb, '{cases}', (select jsonb_agg(case when e->>'id' = 'terra' then '{"id": "paquet", "nom": "Paquet Front", "poids": 5, "paquet": 1, "energie": 0, "lingots": 0, "terra": 0}'::jsonb else e end order by n) from jsonb_array_elements(valeur::jsonb -> 'cases') with ordinality x(e, n)))::text where cle = 'roue_front';
-- BASCULE 4 (avec le jeu) : 5 % par nuit
-- update config_jeu set valeur = jsonb_set(valeur::jsonb, '{coffre_interet}', '0.05')::text where cle = 'clans_s3';
