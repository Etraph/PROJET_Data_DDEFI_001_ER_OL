# Cahier des charges : HICPxT index forecasting

| Ligne | Réponse |
|---|---|
| **Persona** | We are a team of inflation strategists in the Global Markets division at a new investment bank, Centrale Investment Bank (CIB). The newly formed team is tasked with building the internal inflation models for both external and internal clients. The internal client of interest is the Euro Inflation Trading desk, which provides liquidity in inflation-linked products, mainly inflation-linked bonds and inflation swaps on a variety of Eurozone inflation indexes. |
| **La décision servie** | The traders decide to enter a 3m horizon relative value OAT break-even trade based on the strategists' forecast of Eurozone HICPxT and need an inflation forecast for the current and next month to assess whether the trade is rich or cheap; an incorrect forecast can lead the trader to overestimate/underestimate the accrual carry on his break-even. |
| **La cible** | The model forecasts the first-published (not flash) index levels of the euro-area HICP excluding tobacco (Eurostat) for the next two reference months not yet published at the forecast date (after the full release of month M-1 and before the flash for month M), each becoming known when Eurostat publishes the full release around mid-month N+1 (later for January). |
| **La métrique** | The forecast is scored by the absolute error, in basis points, between the forecast and the first full release year-on-year HICPxT rate (as published, rounded to one decimal), separately for months M and M+1 and summarised by the mean absolute error (MAE); it is useful to the traders only if its MAE is at least 20 % lower than that of the seasonal benchmark (average monthly change of the same calendar month over the previous [1/2/3] years) on both months, the benchmark window and the threshold being fixed before the test results are examined. |
| **Les données** | HICPxT components |
| **Les garde-fous** | Only information publicly available at the forecast date may be used, every input observation being stored with its actual publication date, and only the first-published vintage of each value is kept (later revisions dropped, flash estimates allowed as inputs when published before the forecast date); the project uses aggregate public data only, with no private data. |
| **Les livrables** | X |
| **Qui sommes-nous** | **Olivier** - Prépa MPSI/MP à La Réunion, puis ECM. J'ai effectué une année de césure au sein d'un desk de trading d'obligations souveraines européennes au Crédit Agricole CIB, d'abord en stage, puis en CDD. J'ai choisi DDEFi pour me former et consolider mes connaissances en statistiques, data science et marchés financiers, acquises durant ma césure. J'ai une appétence pour le trading sur les produits de taux et la macroéconomie. J'aspire à une carrière en trading institutionnel, principalement sur des produits de taux (vanille ou dérivés).<br><br>**Ethan** - Prépa MPSI/MP à Paris, puis ECM. J'ai commencé par une alternance en recherche en économétrie, puis, lors d'un échange à Amsterdam, je me suis tourné vers la finance quantitative. S'en est suivie une année de césure en Risk aux CIB de Natixis et du Crédit Agricole, respectivement côté Market et Corporate Credit, en parallèle d'un rôle de diplomate en association. J'ai choisi DDEFi pour renforcer mes compétences en statistiques, data science, marchés financiers et pour approfondir mes connaissances en finance d'entreprise (suite de CACIB). Je suis particulièrement intéressé par la macroéconomie, la dette et le crédit. J'aspire à une carrière en debt advisory, parallèle ou bien suivie d'un travail sur les affaires publiques bancaires. |

## Ce que le projet ne fait pas

- X
- XX
- XXX

## Les questions posées au commanditaire (réponses supposées, à confirmer)

1. Que coûte un bon client refusé ? Réponse retenue : 600 € de marge perdue (`config.yaml`).
2. Que coûte un défaut accepté ? Réponse retenue : 4 500 € de perte attendue.
3. Combien de dossiers peut-on revoir à la main par mois ? Pas encore répondu : conditionne la zone « revoir ».
