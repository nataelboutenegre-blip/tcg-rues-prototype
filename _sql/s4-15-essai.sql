-- s4-15 : essai des offensives, à lancer DANS UNE TRANSACTION ANNULÉE, après s4-15-offensives.sql (sans son commit).
-- Deux joueurs réels, huit communes libres d'un coin où l'attaquant n'a rien ; tout est annulé par l'exception finale.
do $t$
declare a uuid := 'be0515d7-31de-40a3-9834-f0fb97ef0d89'; d uuid; c0 communes; codes text[]; cib text[]; r text := ''; j jsonb;
  o front_offensives; t front_sieges; k front_sieges; v_att integer; v_reste integer; v_msg text; ea numeric; ed numeric;
begin
  update config_jeu set valeur = jsonb_set(valeur::jsonb, '{actif}', '1')::text where cle = 'offensives';
  select j2.id into d from joueurs j2 where j2.id <> a and not meme_clan(a, j2.id) and exists (select 1 from possessions p where p.joueur_id = j2.id) order by j2.id limit 1;
  select c.* into c0 from (select k1.* from communes k1 where k1.departement in ('23', '48', '15', '19', '46', '58', '52', '36') and k1.tier = 'commun' and k1.latitude is not null
            and not exists (select 1 from possessions p where p.commune_code = k1.code) order by k1.code limit 240) c
   where communes_proches(a, c.code, 45) = 0 and communes_proches(d, c.code, 45) = 0 limit 1;
  if c0.code is null then raise exception 'ESSAI : pas de coin libre'; end if;
  select array_agg(x.code order by x.dd) into codes from (select k2.code, dist_km(k2.latitude, k2.longitude, c0.latitude, c0.longitude) dd from communes k2
     where k2.tier = 'commun' and k2.latitude between c0.latitude - 0.3 and c0.latitude + 0.3 and k2.longitude between c0.longitude - 0.4 and c0.longitude + 0.4
       and not exists (select 1 from possessions p where p.commune_code = k2.code) order by 2 limit 8) x;
  if coalesce(array_length(codes, 1), 0) < 8 then raise exception 'ESSAI : pas 8 communes libres autour de %', c0.nom; end if;
  insert into possessions (commune_code, joueur_id, acquired_at, saison) select x, d, now() - interval '2 days', saison_en_cours_id() from unnest(codes[1:4]) x;
  insert into possessions (commune_code, joueur_id, acquired_at, saison) select x, a, now() - interval '2 days', saison_en_cours_id() from unnest(codes[5:8]) x;
  update joueurs set front_energie = 120, front_energie_maj = now() where id in (a, d);
  cib := codes[1:3];
  r := r || 'lieu ' || c0.nom || ' (' || c0.departement || ') | ';

  -- 1. estimer, lancer
  perform set_config('request.jwt.claim.sub', a::text, true);
  j := offensive_estimer(cib);
  r := r || '1 refus=' || coalesce(j ->> 'refus', 'aucun') || ' mises=' || jsonb_array_length(j -> 'mises') || ' pose=' || (j ->> 'pose') || ' | ';
  j := offensive_lancer(cib, 10);
  select * into o from front_offensives where attaquant = a and fini_le is null;
  select * into t from front_sieges where offensive_id = o.id and attaquant = a and fini_le is null;
  select front_energie_lire(front_energie, front_energie_maj) into ea from joueurs where id = a;
  r := r || '2 tete=' || (select nom from communes where code = t.commune_code) || ' degats=' || round(t.degats, 1) || ' attente=' || t.attente || ' energieA=' || round(ea) || ' (attendu 107) mises_dans_les_8=' || (o.mises <@ codes[5:8]) || ' | ';

  -- 3. le temps passe : la commune de tête tombe, l'énergie suit
  update front_sieges set cree_le = now() - interval '30 minutes' where id = t.id;
  select attente into v_att from front_sieges where id = t.id; update front_sieges set attente = 0 where id = t.id;
  v_reste := siege_appliquer(t.id, v_att); update front_sieges set attente = attente + v_reste where id = t.id and fini_le is null;
  select * into o from front_offensives where id = o.id;
  select * into t from front_sieges where offensive_id = o.id and attaquant = a and fini_le is null;
  select front_energie_lire(front_energie, front_energie_maj) into ea from joueurs where id = a;
  r := r || '3 prises=' || o.prises || ' rang=' || o.rang || ' cible1_a_A=' || exists (select 1 from possessions where commune_code = cib[1] and joueur_id = a)
       || ' nouvelle_tete=' || coalesce((select nom from communes where code = t.commune_code), '?') || '(' || (t.commune_code = cib[2]) || ') degats=' || round(t.degats, 1) || ' attente=' || t.attente
       || ' energieA=' || round(ea) || ' (rien rendu : 107) elan=' || offensive_elan(a, t.commune_code) || ' | ';

  -- 4. le défenseur vide la jauge : la réserve encaisse, le surplus part en contre-offensive
  perform set_config('request.jwt.claim.sub', d::text, true);
  perform siege_renforcer(cib[2], a, 15);
  select * into t from front_sieges where id = t.id;
  select * into k from front_sieges where offensive_id = o.id and attaquant = d and fini_le is null;
  select front_energie_lire(front_energie, front_energie_maj) into ed from joueurs where id = d;
  r := r || '4 tete degats=' || round(t.degats, 1) || ' attente=' || t.attente || ' defendu=' || t.defendu || ' contre_sur=' || coalesce((select nom from communes where code = k.commune_code), 'AUCUNE')
       || '(' || (k.commune_code = o.mises[1]) || ') degats=' || round(coalesce(k.degats, 0), 1) || ' attente=' || coalesce(k.attente, 0) || ' energieD=' || round(ed) || ' (105) | ';

  -- 5. l'attaquant repousse : la contre-offensive se ferme, le surplus repart à l'attaque
  perform set_config('request.jwt.claim.sub', a::text, true);
  j := offensive_vague(4);
  select * into k from front_sieges where id = k.id; select * into t from front_sieges where id = t.id;
  select front_energie_lire(front_energie, front_energie_maj) into ed from joueurs where id = d;
  r := r || '5 contre=' || coalesce(k.resultat, 'ouverte') || ' tete degats=' || round(t.degats, 1) || ' attente=' || t.attente || ' mise=' || t.energie_mise || ' energieD=' || round(ed) || ' | ';

  -- 6. le défenseur repart, le temps passe : il prend la première commune mise en jeu
  perform set_config('request.jwt.claim.sub', d::text, true);
  perform siege_renforcer(cib[2], a, 30);
  select * into k from front_sieges where offensive_id = o.id and attaquant = d and fini_le is null;
  r := r || '6 contre rouverte=' || (k.id is not null) || ' degats=' || round(coalesce(k.degats, 0), 1) || ' attente=' || coalesce(k.attente, 0) || ' long=' || (k.long_depuis is not null);
  update front_sieges set cree_le = now() - interval '3 hours', long_depuis = case when long_depuis is not null then now() - interval '3 hours' end where id = k.id;
  select attente into v_att from front_sieges where id = k.id; update front_sieges set attente = 0 where id = k.id;
  if v_att > 0 then v_reste := siege_appliquer(k.id, v_att); update front_sieges set attente = attente + v_reste where id = k.id and fini_le is null; end if;
  select * into k from front_sieges where id = k.id;
  if k.fini_le is null and k.assaut_le is not null then   -- assaut final annoncé : on fait passer les 30 min
    update front_sieges set assaut_le = now() - interval '1 minute' where id = k.id; perform siege_conquerir(k.id); select * into k from front_sieges where id = k.id;
  end if;
  select * into o from front_offensives where id = o.id;
  r := r || ' -> ' || coalesce(k.resultat, 'en cours ' || round(k.degats, 1)) || ' perdues=' || o.perdues || ' rang_mise=' || o.rang_mise || ' mise1_a_D=' || exists (select 1 from possessions where commune_code = o.mises[1] and joueur_id = d)
       || ' contre_suivante=' || coalesce((select c.nom || ' degats ' || round(f.degats, 1) || ' attente ' || f.attente from front_sieges f join communes c on c.code = f.commune_code where f.offensive_id = o.id and f.attaquant = d and f.fini_le is null), 'aucune') || ' | ';

  -- 7. pas de fuite
  perform set_config('request.jwt.claim.sub', a::text, true);
  begin j := offensive_dissoudre(); r := r || '7 DISSOUTE (ne devrait pas) | ';
  exception when others then get stacked diagnostics v_msg = message_text; r := r || '7 refus : ' || v_msg || ' | '; end;
  begin perform siege_abandonner(cib[2]); r := r || '7b ABANDON (ne devrait pas) | ';
  exception when others then get stacked diagnostics v_msg = message_text; r := r || '7b refus : ' || v_msg || ' | '; end;
  begin perform siege_vague(cib[2], 3); r := r || '7c VAGUE DIRECTE (ne devrait pas) | ';
  exception when others then get stacked diagnostics v_msg = message_text; r := r || '7c refus : ' || v_msg || ' | '; end;

  -- 8. l'attaquant repousse encore, puis se retire
  j := offensive_vague(25);
  r := r || '8 contre=' || coalesce((select string_agg(coalesce(f.resultat, 'ouverte'), ',' order by f.id) from front_sieges f where f.offensive_id = o.id and f.attaquant = d), '-');
  select * into t from front_sieges where offensive_id = o.id and attaquant = a and fini_le is null;
  r := r || ' tete degats=' || round(coalesce(t.degats, 0), 1) || ' attente=' || coalesce(t.attente, 0) || ' | ';
  select front_energie_lire(front_energie, front_energie_maj) into ea from joueurs where id = a;
  j := offensive_dissoudre();
  select * into o from front_offensives where id = o.id;
  r := r || '9 offensive=' || coalesce(o.resultat, 'EN COURS') || ' sieges_ouverts=' || (select count(*) from front_sieges where offensive_id = o.id and fini_le is null)
       || ' energieA ' || round(ea) || ' -> ' || (select round(front_energie_lire(front_energie, front_energie_maj)) from joueurs where id = a) || ' | ';

  -- 10. un siège simple marche comme avant (l'énergie qui attend est rendue à la prise)
  perform siege_vague(codes[4], 12);
  select * into t from front_sieges where attaquant = a and commune_code = codes[4] and fini_le is null;
  select front_energie_lire(front_energie, front_energie_maj) into ea from joueurs where id = a;
  update front_sieges set cree_le = now() - interval '30 minutes' where id = t.id;
  select attente into v_att from front_sieges where id = t.id; update front_sieges set attente = 0 where id = t.id;
  v_reste := siege_appliquer(t.id, v_att); update front_sieges set attente = attente + v_reste where id = t.id and fini_le is null;
  select * into t from front_sieges where id = t.id;
  r := r || '10 siege simple=' || coalesce(t.resultat, 'en cours') || ' offensive_id=' || coalesce(t.offensive_id::text, 'null') || ' energieA ' || round(ea) || ' -> ' || (select round(front_energie_lire(front_energie, front_energie_maj)) from joueurs where id = a)
       || ' | sieges lies : ' || (select string_agg(case when f.attaquant = a then 'A' else 'D' end || ':' || coalesce(f.resultat, 'ouvert'), ' ' order by f.id) from front_sieges f where f.offensive_id = o.id);
  raise exception 'RESULTAT %', r;
end $t$;
