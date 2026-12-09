-- Saison 4, pass « Sommets d'hiver » : la Collection Cimes (niveau 0) et le Paquet Glacier (niveau 3) sont dessinés (patch592).
--  1. les deux récompenses deviennent disponibles (le pass reste fermé : pass_saisons.debut est nul) ;
--  2. vraies descriptions des quatre articles, qui restent hors vente (réservés au pass) ;
--  3. les quatre objets sur le compte de Nataël, pour l'essai sur téléphone.
-- On peut le relancer.
begin;

update public.pass_recompenses set dispo = true
where saison = 'saison-4' and payant and niveau in (0, 3) and valeur in ('pack-cimes', 'paquet-glacier');

update public.euros_articles a set description = v.d
from (values
  ('skin-cimes',     'L''aube sur la photo : des sommets enneigés sortent à l''horizon, la neige tombe'),
  ('dos-cimes',      'Un grand sommet au lever du soleil, au-dessus d''une mer de nuages'),
  ('pack-cimes',     'Le dos et le skin Cimes, réservés au pass Sommets d''hiver'),
  ('paquet-glacier', 'Un bloc de glace taillée, la neige posée dessus')
) as v(id, d) where a.id = v.id;

insert into public.euros_inventaire (joueur_id, article_id)
select j.id, x.id from public.joueurs j, (values ('pack-cimes'), ('dos-cimes'), ('skin-cimes'), ('paquet-glacier')) as x(id)
where j.id::text like 'be0515d7%'
on conflict do nothing;

commit;

-- Contrôle : 2 récompenses disponibles, 4 articles hors vente, 4 objets chez Nataël.
select (select count(*) from public.pass_recompenses where saison = 'saison-4' and payant and niveau in (0, 3) and dispo) as dispo,
       (select count(*) from public.euros_articles where id in ('skin-cimes', 'dos-cimes', 'pack-cimes', 'paquet-glacier') and not actif) as hors_vente,
       (select count(*) from public.euros_inventaire i join public.joueurs j on j.id = i.joueur_id where j.id::text like 'be0515d7%' and i.article_id in ('skin-cimes', 'dos-cimes', 'pack-cimes', 'paquet-glacier')) as chez_natael,
       (select debut from public.pass_saisons where saison = 'saison-4') as pass_ouvert_le;
