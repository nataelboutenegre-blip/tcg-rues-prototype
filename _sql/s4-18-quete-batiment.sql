-- s4-18 : la quête « Construis ou améliore un bâtiment » ne comptait pas les améliorations (signalé par H34VEN le 15/12).
-- Elle ne lisait que batiments_historique (les constructions) ; les améliorations sont dans batiments_ameliorations. Rejouable.
begin;
do $q$
declare d text;
  a text := 'select count(*) into v_bat from batiments_historique b where b.joueur_id = p_uid and b.cree_le >= v_minuit;';
begin
  d := pg_get_functiondef('public.quetes_liste'::regproc);
  if position('s4-18' in d) > 0 then return; end if;
  if position(a in d) = 0 then raise exception 'quetes_liste : repère introuvable'; end if;
  d := replace(d, a, 'select (select count(*) from batiments_historique b where b.joueur_id = p_uid and b.cree_le >= v_minuit)'
    || ' + (select count(*) from batiments_ameliorations a where a.joueur_id = p_uid and a.le >= v_minuit) into v_bat;   -- s4-18 : les améliorations comptent');
  execute d;
end $q$;
commit;
