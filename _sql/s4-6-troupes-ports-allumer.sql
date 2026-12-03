-- s4-6 : JOUR J (13/12/2026), après s4-2 (entrée des pays) : on allume les troupes et le Port (serveur : s4-5).
-- Éteindre : remettre 0 aux deux lignes. Le jeu suit tout seul (mes_batiments renvoie troupes.actif et ports_ouverts).
begin;
update config_jeu set valeur = jsonb_set(valeur::jsonb, '{troupes,actif}', '1')::text where cle = 'siege';
update config_jeu set valeur = (valeur::jsonb || '{"ports_ouverts": 1}'::jsonb)::text where cle = 'batiments';
commit;
select troupes_actives() troupes, ports_ouverts() ports, (select count(*) from littoral) littoral,
       (select count(*) from littoral l join communes c on c.code = l.code) littoral_en_jeu;
