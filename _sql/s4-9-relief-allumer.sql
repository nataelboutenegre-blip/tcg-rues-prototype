-- s4-9 : allume les règles de relief (s4-8) : la pente et la zone de forteresse selon le relief.
-- Jour J (13/12), avec s4-6 (troupes et Port). Pour éteindre : remettre 0.
update config_jeu set valeur = jsonb_set(valeur::jsonb, '{relief,actif}', '1')::text where cle = 'siege';
select relief_actif() as relief_allume;
