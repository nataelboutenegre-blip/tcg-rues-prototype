# Vidéos de promotion (décembre 2026)

- `telecharger-video.py` : à lancer par Nataël (clé Supabase dans l'environnement) → `brut/carte-video.json` (possessions, prises de la saison, couleurs ; joueurs numérotés, aucun pseudo). Ignoré par git.
- `storyboards/` : `story.html` + `rendre.py` (Playwright) → les planches des vidéos 1 « Qui possède ta ville ? », 2 « La carte vivante », 5 « Pouce ». Territoires simulés, pseudos inventés.
- `carte-vivante/` : la vidéo 2, rendue avec les vraies données.
  1. `prep.py` : contours du jeu → pixels (1080 × 1920), chronologie réelle (une commune s'allume à son acquisition, clignote à chaque prise d'assaut) → `donnees.json`.
  2. `film.html` : le film image par image (`window.image(n)`, 600 images à 30 i/s : 0-419 la saison, 420-509 la phrase, 510-599 la signature).
  3. `rendre.py <début> <fin>` : images JPEG ; `rendre.py cles 20,150,…` : images de contrôle.
  4. `son.py` : bande-son synthétique (un battement par jour de saison, crépitement des prises, deux impacts, un accord). Non écoutée par Claude.
  5. ffmpeg : une vidéo par scène, assemblage sans réencodage, son normalisé à −14 LUFS.
- `qui-possede/` : la vidéo 1, une version par ville, avec les vraies données (15 s, 450 images).
  1. `prep1.py` : la liste `VILLES` (code, département) → géométrie fine (zoom jusqu'à ×30), propriétaire du moment, fiche de chaque ville (population, rareté, clan, jours, communes du propriétaire à 40 km) → `donnees1.json`. Aucun pseudo : le clan seulement.
  2. `ville.html?i=<rang>` : le film (0-2 s la question, 2-5 s la plongée et la fiche, 5-8 s le clan, 8-12 s le siège et la prise, 12-15 s la signature).
  3. `rendre1.py <rang> film 0 450` ou `rendre1.py <rang> cles 40,200,…` ; `son1.py` (une seule bande-son pour toutes les villes, non écoutée par Claude) ; `monter.sh <rang> <nom>` : film, version Discord, version muette, couverture.
- Les chemins des scripts pointent vers le dossier de travail de Claude (`/home/claude/video-promo`) : à adapter pour les relancer ailleurs.
- Limite connue : pour les communes prises d'assaut, la date d'entrée en jeu du premier défenseur n'est pas dans les données ; elle est placée au hasard dans les 36 h avant la première prise.
