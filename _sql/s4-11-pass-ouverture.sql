-- s4-11 : ouvre le pass « Sommets d'hiver » (jour J, après la clôture de la saison 3). L'XP du pass commence à compter.
-- La vente : seulement après un achat d'essai (comme pour le pass de la saison 3).
update public.pass_saisons set debut = now() where saison = 'saison-4' and debut is null;
update public.euros_articles set actif = false where id = 'pass-s3';
-- update public.euros_articles set actif = true where id = 'pass-s4';   -- la mise en vente
select saison, nom, debut, fin from public.pass_saisons where saison = 'saison-4';
