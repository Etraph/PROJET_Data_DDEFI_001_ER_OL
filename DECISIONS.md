# Journal des décisions

Une entrée par décision, datée, avec l'alternative rejetée et la raison. L'équipe qui vous audite lit ce fichier avant le code.
Une décision sans alternative n'est pas une décision, c'est un constat.

## 2026-12-02 · Kickstart

- Décision : commencer notre projet. 
- Alternative rejetée : procrastiner.
- Preuve : `docs/cahier-des-charges.md`. Première version des parties Persona, Décision, Cible, Métrique, Garde-fous, Données. Ajout des présentations des contributeurs. 

## 2026-12-30 · Source des données HICP en première publication

- Décision : lire `prc_hicp_fp` jusqu'en décembre 2025, puis `prc_hicp_fpd` à partir de janvier 2026, en base 2015=100 et avec `release = FIN`. Le taux annuel est celui publié (`RCH_A`).
- Alternative rejetée : `prc_hicp_fpd` seul, qui couvre pourtant 1996 à aujourd'hui. Son historique d'avant 2026 est presque identique aux données révisées : il ferait entrer des révisions dans le backtest.
- Alternative rejetée : `teicp240`, qui contient des chiffres révisés sans permettre de distinguer les premières publications des révisions au sein de la série.
- Preuve : `src/hicp/data.py`, `tests/test_hicp_data.py`. En décembre 2025, l'indice hors tabac vaut 128,91 dans le premier jeu et 128,90 dans le second.
- Reste ouvert : la date de publication de chaque observation, que l'API ne fournit pas, et le raccord des composantes entre l'ancienne et la nouvelle classification.

## À écrire avant `make compare` (jalon 2)

- **Règle du champion** : [quel modèle gagne, sur quelle métrique, avec quel intervalle, et ce qu'on fait en cas d'égalité]. Tant que ce titre n'est pas écrit ici, `make compare` refuse de tourner.
