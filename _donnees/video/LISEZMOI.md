# Vidéos de promotion (décembre 2026)

- `telecharger-video.py` : à lancer par Nataël (clé Supabase dans l'environnement) → `brut/carte-video.json` (possessions, prises de la saison, couleurs ; joueurs numérotés, aucun pseudo). Ignoré par git.
- `storyboards/` : `story.html` + `rendre.py` (Playwright) → les planches des vidéos 1 « Qui possède ta ville ? », 2 « La carte vivante », 5 « Pouce ». Territoires simulés, pseudos inventés.
- `carte-vivante/` : la vidéo 2, rendue avec les vraies données.
  1. `prep.py` : contours du jeu → pixels (1080 × 1920), chronologie réelle (une commune s'allume à son acquisition, clignote à chaque prise d'assaut) → `donnees.json`.
  2. `film.html` : le film image par image (`window.image(n)`, 600 images à 30 i/s : 0-419 la saison, 420-509 la phrase, 510-599 la signature).
  3. `rendre.py <début> <fin>` : images JPEG ; `rendre.py cles 20,150,…` : images de contrôle.
  4. `son.py` : bande-son synthétique (un battement par jour de saison, crépitement des prises, deux impacts, un accord). Non écoutée par Claude.
  5. ffmpeg : une vidéo par scène, assemblage sans réencodage, son normalisé à −14 LUFS.
- Les chemins des scripts pointent vers le dossier de travail de Claude (`/home/claude/video-promo`) : à adapter pour les relancer ailleurs.
- Limite connue : pour les communes prises d'assaut, la date d'entrée en jeu du premier défenseur n'est pas dans les données ; elle est placée au hasard dans les 36 h avant la première prise.
