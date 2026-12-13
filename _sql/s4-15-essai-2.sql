-- s4-15 : deuxième essai des offensives (cas limites), à lancer DANS UNE TRANSACTION ANNULÉE, une fois s4-15-offensives.sql installé.
-- Chaque scénario repart du même décor (sous-bloc annulé). Le cron n'est pas appelé (il toucherait les vrais sièges) : pg_temp.tic refait son geste sur un seul siège.
create function pg_temp.tic(p_id bigint) returns void language plpgsql as $x$
declare v integer; w integer;
begin
  select attente into v from public.front_sieges where id = p_id and fini_le is null;
  if coalesce(v, 0) > 0 then
    update public.front_sieges set attente = 0 where id = p_id; w := public.siege_appliquer(p_id, v);
    update public.front_sieges set attente = attente + w where id = p_id and fini_le is null;
  end if;
  perform public.siege_conquerir(f.id) from public.front_sieges f
    where f.id = p_id and f.fini_le is null and f.assaut_le is not null and f.assaut_le <= now() and f.degats >= public.siege_resistance(f.commune_code, f.attaquant) - 0.51;
end $x$;

do $t$
declare a uuid := 'be0515d7-31de-40a3-9834-f0fb97ef0d89'; d uuid; e uuid; z uuid; c0 communes; codes text[]; cib text[]; r text := ''; j jsonb; v_cle text;
  o front_offensives; t front_sieges; k front_sieges; y front_sieges; m1 numeric; m2 numeric; n1 numeric;
begin
  update config_jeu set valeur = jsonb_set(valeur::jsonb, '{actif}', '1')::text where cle = 'offensives';
  select m.joueur_id, m2.joueur_id into d, e from clan_membres m join clan_membres m2 on m2.clan_id = m.clan_id and m2.joueur_id <> m.joueur_id
   where m.joueur_id <> a and not meme_clan(a, m.joueur_id) order by m.joueur_id, m2.joueur_id limit 1;
  select j2.id into z from joueurs j2 where j2.id not in (a, d, e) and not meme_clan(j2.id, a) and not meme_clan(j2.id, d) order by j2.id limit 1;
  if d is null or e is null or z is null then raise exception 'ESSAI : pas assez de joueurs'; end if;
  select c.* into c0 from (select k1.* from communes k1 where k1.departement in ('23', '48', '15', '19', '46', '58', '52', '36') and k1.tier = 'commun' and k1.latitude is not null
            and not exists (select 1 from possessions p where p.commune_code = k1.code) order by k1.code limit 240) c
   where communes_proches(a, c.code, 45) = 0 and communes_proches(d, c.code, 45) = 0 and communes_proches(z, c.code, 45) = 0 limit 1;
  if c0.code is null then raise exception 'ESSAI : pas de coin libre'; end if;
  select array_agg(x.code order by x.dd) into codes from (select k2.code, dist_km(k2.latitude, k2.longitude, c0.latitude, c0.longitude) dd from communes k2
     where k2.tier = 'commun' and k2.latitude between c0.latitude - 0.3 and c0.latitude + 0.3 and k2.longitude between c0.longitude - 0.4 and c0.longitude + 0.4
       and not exists (select 1 from possessions p where p.commune_code = k2.code) order by 2 limit 10) x;
  if coalesce(array_length(codes, 1), 0) < 10 then raise exception 'ESSAI : pas 10 communes libres autour de %', c0.nom; end if;
  insert into possessions (commune_code, joueur_id, acquired_at, saison) select x, d, now() - interval '2 days', saison_en_cours_id() from unnest(codes[1:4]) x;
  insert into possessions (commune_code, joueur_id, acquired_at, saison) select x, a, now() - interval '2 days', saison_en_cours_id() from unnest(codes[5:8]) x;
  insert into possessions (commune_code, joueur_id, acquired_at, saison) select x, z, now() - interval '2 days', saison_en_cours_id() from unnest(codes[9:10]) x;
  update joueurs set front_energie = 120, front_energie_maj = now() where id in (a, d, e, z);
  cib := codes[1:3];
  select cle into v_cle from config_jeu where valeur like '%points_par_energie%' and valeur like '%"nuit"%' limit 1;
  r := 'lieu ' || c0.nom || ' ## ';

  begin r := r || 'S1 nuit : ';
    perform set_config('request.jwt.claim.sub', a::text, true);
    m1 := siege_mult(a, cib[1]);
    update config_jeu set valeur = jsonb_set(valeur::jsonb, '{nuit,fin}', '24')::text where cle = v_cle;
    m2 := siege_mult(a, cib[1]);
    r := r || 'mode=' || coalesce(siege_nuit_mode(), 'JOUR') || ' mult ' || round(m1, 2) || ' -> ' || round(m2, 2);
    j := offensive_lancer(cib, 10);
    select * into o from front_offensives where attaquant = a and fini_le is null;
    select * into t from front_sieges where offensive_id = o.id and attaquant = a and fini_le is null;
    r := r || ' lancee tete degats=' || round(t.degats, 1) || ' attente=' || t.attente;
    perform set_config('request.jwt.claim.sub', d::text, true);
    perform siege_renforcer(cib[1], a, 15);
    select * into k from front_sieges where offensive_id = o.id and attaquant = d and fini_le is null;
    r := r || ' contre ouverte=' || (k.id is not null) || ' degats=' || round(coalesce(k.degats, 0), 1) || ' attente=' || coalesce(k.attente, 0);
    update front_sieges set cree_le = now() - interval '1 hour' where id = k.id; perform pg_temp.tic(k.id);
    select * into k from front_sieges where id = k.id;
    r := r || ' apres 1 h=' || coalesce(k.resultat, 'en cours ' || round(k.degats, 1));
    raise exception 'fin';
  exception when others then if sqlerrm <> 'fin' then r := r || ' ERREUR ' || sqlerrm; end if; r := r || ' ## '; end;

  begin r := r || 'S2 garnison sur la cible 2 : ';
    insert into front_garnisons (commune_code, joueur_id, energie) values (cib[2], d, 5);
    perform set_config('request.jwt.claim.sub', a::text, true);
    j := offensive_lancer(cib, 20);
    select * into o from front_offensives where attaquant = a and fini_le is null;
    select * into t from front_sieges where offensive_id = o.id and attaquant = a and fini_le is null;
    update front_sieges set cree_le = now() - interval '30 minutes' where id = t.id; perform pg_temp.tic(t.id);
    select * into o from front_offensives where id = o.id;
    select * into t from front_sieges where offensive_id = o.id and attaquant = a and fini_le is null;
    r := r || 'prises=' || o.prises || ' tete=' || (t.commune_code = cib[2]) || ' long=' || (t.long_depuis is not null) || ' degats=' || round(t.degats, 1) || ' attente=' || t.attente
         || ' garnison 5 -> ' || coalesce((select energie::text from front_garnisons where commune_code = cib[2]), 'partie') || ' touchee=' || t.garnison_touchee;
    raise exception 'fin';
  exception when others then if sqlerrm <> 'fin' then r := r || ' ERREUR ' || sqlerrm; end if; r := r || ' ## '; end;

  begin r := r || 'S3 allie de clan : ';
    perform set_config('request.jwt.claim.sub', a::text, true);
    j := offensive_lancer(cib, 10);
    select * into o from front_offensives where attaquant = a and fini_le is null;
    r := r || 'cles mon_offensive=' || (select string_agg(x, ',') from jsonb_object_keys(mon_offensive()) x);
    perform set_config('request.jwt.claim.sub', e::text, true);
    perform siege_renforcer(cib[1], a, 20);
    select * into t from front_sieges where offensive_id = o.id and attaquant = a and fini_le is null;
    select * into k from front_sieges where offensive_id = o.id and fini_le is null and attaquant <> a;
    r := r || ' tete degats=' || round(t.degats, 1) || ' attente=' || t.attente || ' contre au nom du defenseur=' || (k.attaquant = d) || ' sur mise1=' || (k.commune_code = o.mises[1])
         || ' degats=' || round(k.degats, 1) || ' attente=' || k.attente || ' energie allie=' || (select round(front_energie_lire(front_energie, front_energie_maj)) from joueurs where id = e)
         || ' defenseur=' || (select round(front_energie_lire(front_energie, front_energie_maj)) from joueurs where id = d);
    update front_sieges set cree_le = now() - interval '1 hour' where id = k.id; perform pg_temp.tic(k.id);
    select * into o from front_offensives where id = o.id;
    perform set_config('request.jwt.claim.sub', d::text, true);
    r := r || ' apres 1 h : perdues=' || o.perdues || ' mise1 au defenseur=' || exists (select 1 from possessions where commune_code = o.mises[1] and joueur_id = d)
         || ' contre_moi=' || jsonb_array_length(offensives_contre_moi());
    raise exception 'fin';
  exception when others then if sqlerrm <> 'fin' then r := r || ' ERREUR ' || sqlerrm; end if; r := r || ' ## '; end;

  begin r := r || 'S4 24 h sans vague, sans contre-offensive : ';
    perform set_config('request.jwt.claim.sub', a::text, true);
    j := offensive_lancer(cib, 10);
    select * into o from front_offensives where attaquant = a and fini_le is null;
    select * into t from front_sieges where offensive_id = o.id and attaquant = a and fini_le is null;
    n1 := (select round(front_energie_lire(front_energie, front_energie_maj)) from joueurs where id = a);
    perform siege_fermer(t.id, 'tombee');
    select * into o from front_offensives where id = o.id;
    r := r || 'offensive=' || coalesce(o.resultat, 'OUVERTE') || ' sieges ouverts=' || (select count(*) from front_sieges where offensive_id = o.id and fini_le is null)
         || ' energie ' || n1 || ' -> ' || (select round(front_energie_lire(front_energie, front_energie_maj)) from joueurs where id = a) || ' (attente ' || t.attente || ')';
    raise exception 'fin';
  exception when others then if sqlerrm <> 'fin' then r := r || ' ERREUR ' || sqlerrm; end if; r := r || ' ## '; end;

  begin r := r || 'S5 24 h sans vague pendant une contre-offensive : ';
    perform set_config('request.jwt.claim.sub', a::text, true);
    j := offensive_lancer(cib, 10);
    select * into o from front_offensives where attaquant = a and fini_le is null;
    perform set_config('request.jwt.claim.sub', d::text, true);
    perform siege_renforcer(cib[1], a, 15);
    select * into t from front_sieges where offensive_id = o.id and attaquant = a and fini_le is null;
    perform siege_fermer(t.id, 'tombee');
    select * into o from front_offensives where id = o.id;
    r := r || 'tete tombee -> offensive ouverte=' || (o.fini_le is null) || ' contre ouverte=' || exists (select 1 from front_sieges where offensive_id = o.id and attaquant = d and fini_le is null);
    perform set_config('request.jwt.claim.sub', a::text, true);
    j := offensive_vague(10);
    select * into t from front_sieges where offensive_id = o.id and attaquant = a and fini_le is null;
    r := r || ' ; vague 10 -> contre=' || (select string_agg(coalesce(f.resultat, 'ouverte'), ',' order by f.id) from front_sieges f where f.offensive_id = o.id and f.attaquant = d)
         || ' tete rouverte sur cible1=' || coalesce((t.commune_code = cib[1])::text, 'NON') || ' degats=' || round(coalesce(t.degats, 0), 1) || ' attente=' || coalesce(t.attente, 0);
    perform set_config('request.jwt.claim.sub', d::text, true);
    perform siege_renforcer(cib[1], a, 12);
    select * into t from front_sieges where offensive_id = o.id and attaquant = a and fini_le is null;
    select * into k from front_sieges where offensive_id = o.id and attaquant = d and fini_le is null;
    perform siege_fermer(t.id, 'tombee');
    select * into o from front_offensives where id = o.id;
    r := r || ' ; renfort 12 -> contre ouverte=' || (k.id is not null) || ' ; tete tombee -> ouverte=' || (o.fini_le is null);
    perform siege_fermer(k.id, 'tombee');
    select * into o from front_offensives where id = o.id;
    r := r || ' ; contre tombee -> offensive=' || coalesce(o.resultat, 'OUVERTE');
    raise exception 'fin';
  exception when others then if sqlerrm <> 'fin' then r := r || ' ERREUR ' || sqlerrm; end if; r := r || ' ## '; end;

  begin r := r || 'S6 un 3e joueur prend la cible 2 avant son tour : ';
    perform set_config('request.jwt.claim.sub', a::text, true);
    j := offensive_lancer(cib, 20);
    select * into o from front_offensives where attaquant = a and fini_le is null;
    select * into t from front_sieges where offensive_id = o.id and attaquant = a and fini_le is null;
    update possessions set joueur_id = z, acquired_at = now(), conquise_le = now() where commune_code = cib[2];
    update front_sieges set cree_le = now() - interval '30 minutes' where id = t.id; perform pg_temp.tic(t.id);
    select * into o from front_offensives where id = o.id;
    select * into t from front_sieges where offensive_id = o.id and attaquant = a and fini_le is null;
    r := r || 'prises=' || o.prises || ' rang=' || o.rang || ' tete sur cible3=' || coalesce((t.commune_code = cib[3])::text, 'AUCUNE') || ' attente=' || coalesce(t.attente, 0);
    raise exception 'fin';
  exception when others then if sqlerrm <> 'fin' then r := r || ' ERREUR ' || sqlerrm; end if; r := r || ' ## '; end;

  begin r := r || 'S7 un 3e joueur prend la commune de tete : ';
    perform set_config('request.jwt.claim.sub', a::text, true);
    j := offensive_lancer(cib, 10);
    select * into o from front_offensives where attaquant = a and fini_le is null;
    n1 := (select round(front_energie_lire(front_energie, front_energie_maj)) from joueurs where id = a);
    perform set_config('request.jwt.claim.sub', z::text, true);
    perform siege_vague(cib[1], 40);
    select * into y from front_sieges where attaquant = z and commune_code = cib[1] and fini_le is null;
    update front_sieges set cree_le = now() - interval '30 minutes' where id = y.id; perform pg_temp.tic(y.id);
    select * into y from front_sieges where id = y.id;
    select * into o from front_offensives where id = o.id;
    select * into t from front_sieges where offensive_id = o.id and attaquant = a and fini_le is null;
    r := r || 'siege du 3e=' || coalesce(y.resultat, 'en cours') || ' offensive ouverte=' || (o.fini_le is null) || ' rang=' || o.rang || ' tete sur cible2=' || coalesce((t.commune_code = cib[2])::text, 'AUCUNE')
         || ' sieges A=' || (select string_agg(coalesce(f.resultat, 'ouvert'), ',' order by f.id) from front_sieges f where f.offensive_id = o.id and f.attaquant = a)
         || ' energie A ' || n1 || ' -> ' || (select round(front_energie_lire(front_energie, front_energie_maj)) from joueurs where id = a);
    raise exception 'fin';
  exception when others then if sqlerrm <> 'fin' then r := r || ' ERREUR ' || sqlerrm; end if; r := r || ' ## '; end;

  begin r := r || 'S8 un 3e joueur prend la commune mise en jeu pendant la contre-offensive : ';
    perform set_config('request.jwt.claim.sub', a::text, true);
    j := offensive_lancer(cib, 10);
    select * into o from front_offensives where attaquant = a and fini_le is null;
    perform set_config('request.jwt.claim.sub', d::text, true);
    perform siege_renforcer(cib[1], a, 15);
    perform set_config('request.jwt.claim.sub', z::text, true);
    perform siege_vague(o.mises[1], 40);
    select * into y from front_sieges where attaquant = z and commune_code = o.mises[1] and fini_le is null;
    update front_sieges set cree_le = now() - interval '30 minutes' where id = y.id; perform pg_temp.tic(y.id);
    select * into y from front_sieges where id = y.id;
    select * into o from front_offensives where id = o.id;
    r := r || 'siege du 3e=' || coalesce(y.resultat, 'en cours') || ' contre=' || (select string_agg(coalesce(f.resultat, 'ouverte'), ',' order by f.id) from front_sieges f where f.offensive_id = o.id and f.attaquant = d)
         || ' offensive ouverte=' || (o.fini_le is null) || ' rang_mise=' || o.rang_mise;
    perform set_config('request.jwt.claim.sub', d::text, true);
    perform siege_renforcer(cib[1], a, 10);
    select * into k from front_sieges where offensive_id = o.id and attaquant = d and fini_le is null;
    r := r || ' ; renfort 10 -> contre sur mise2=' || coalesce((k.commune_code = o.mises[2])::text, 'AUCUNE') || ' degats=' || round(coalesce(k.degats, 0), 1) || ' attente=' || coalesce(k.attente, 0);
    raise exception 'fin';
  exception when others then if sqlerrm <> 'fin' then r := r || ' ERREUR ' || sqlerrm; end if; r := r || ' ## '; end;

  begin r := r || 'S9 epique defendue, assaut final : ';
    update communes set tier = 'epique' where code = cib[1];
    perform set_config('request.jwt.claim.sub', a::text, true);
    j := offensive_lancer(cib, 30);
    select * into o from front_offensives where attaquant = a and fini_le is null;
    select * into t from front_sieges where offensive_id = o.id and attaquant = a and fini_le is null;
    r := r || 'resistance=' || round(siege_resistance(cib[1], a)) || ' degats=' || round(t.degats, 1) || ' attente=' || t.attente;
    update front_sieges set degats = 60 where id = t.id;
    perform set_config('request.jwt.claim.sub', d::text, true);
    perform siege_renforcer(cib[1], a, 1);
    perform set_config('request.jwt.claim.sub', a::text, true);
    j := offensive_vague(40);
    select * into t from front_sieges where id = t.id;
    r := r || ' ; defendue : degats=' || round(t.degats, 1) || ' long=' || (t.long_depuis is not null) || ' attente=' || t.attente;
    update front_sieges set long_depuis = now() - interval '7 hours', cree_le = now() - interval '7 hours' where id = t.id; perform pg_temp.tic(t.id);
    select * into t from front_sieges where id = t.id;
    r := r || ' ; 7 h plus tard : degats=' || round(t.degats, 1) || ' assaut annonce=' || (t.assaut_le is not null) || ' fini=' || (t.fini_le is not null) || ' attente=' || t.attente;
    update front_sieges set assaut_le = now() - interval '1 minute' where id = t.id and assaut_le is not null; perform pg_temp.tic(t.id);
    select * into o from front_offensives where id = o.id;
    select * into t from front_sieges where offensive_id = o.id and attaquant = a and fini_le is null;
    r := r || ' ; 30 min plus tard : prises=' || o.prises || ' tete sur cible2=' || coalesce((t.commune_code = cib[2])::text, 'AUCUNE') || ' degats=' || round(coalesce(t.degats, 0), 1) || ' attente=' || coalesce(t.attente, 0)
         || ' energie A=' || (select round(front_energie_lire(front_energie, front_energie_maj)) from joueurs where id = a) || ' (120 - 33 - 40 = 47)';
    raise exception 'fin';
  exception when others then if sqlerrm <> 'fin' then r := r || ' ERREUR ' || sqlerrm; end if; r := r || ' ## '; end;

  raise exception 'RESULTAT %', r;
end $t$;
